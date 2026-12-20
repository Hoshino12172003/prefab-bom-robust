"""Necessary service bound from a resource-pooled BOM, no optimizer."""
from fractions import Fraction
from collections import Counter, defaultdict
from graphlib import TopologicalSorter
from itertools import accumulate


def compile_bound(i):
    assert not i.history and not i.opening_lots
    resources = {}
    activities = defaultdict(list)
    for a in i.activities.values():
        (s,n), = a.outputs
        (r,u), = a.uses
        assert n==u==1 and s not in resources
        resources[s] = r
        activities[r].append(a)
    final, = set(resources[o.shipment] for o in i.orders.values())
    inputs = {}
    lag = {}
    for r,acts in activities.items():
        lag[r] = min(a.lead for a in acts)
        recipes = []
        for a in acts:
            count = Counter()
            for s,n in a.inputs:
                count[resources[s]] += n
            recipes.append(count)
        common = recipes[0]
        for recipe in recipes[1:]:
            common = common & recipe
        inputs[r] = common
    order = tuple(TopologicalSorter(inputs).static_order())
    due = Counter()
    for o in i.orders.values():
        due[o.due] += o.quantity
    prefix = list(accumulate(due[t] for t in i.post_days))

    def linear(w,x,z,b):
        # Store an affine upper bound as (value at x, constant, pooled coefficients).
        stock = Counter()
        for s,n in x.items():
            stock[resources[s]] += n
        ready = {}
        zero = (0,0,{})
        for r in order:
            prev = zero
            starts = []
            for t,cap in enumerate(i.scenarios[w].post_caps[r]):
                value,const,coef = prev
                prev = value+cap,const+cap,coef
                for child,n in inputs[r].items():
                    v,k,c = ready[child][t]
                    if v < n*prev[0]:
                        prev = Fraction(v,n),Fraction(k,n),{j:Fraction(a,n) for j,a in c.items()}
                starts.append(prev)
            ready[r] = []
            for t in i.post_days:
                v,k,c = zero if t<lag[r] else starts[t-lag[r]]
                ready[r].append((v+stock[r],k,{**c,r:1}))
        loss = [d-v for d,(v,k,c) in zip(prefix,ready[final])]
        peak = loss.index(max(loss))
        if loss[peak]>prefix[-1]-z:
            days = [peak]
            kind = 'OTD'
            rhs = -prefix[-1]
        elif sum(max(0,l) for l in loss)>b:
            days = [t for t,v in enumerate(loss) if v>0]
            kind = 'BD'
            rhs = 0
        else:
            return None
        coeff = Counter()
        for t in days:
            _,k,c = ready[final][t]
            rhs += prefix[t]-k
            coeff.update(c)
        return kind,days,rhs,{s:coeff[resources[s]] for s in sorted(i.terminal.allowed)
                              if coeff[resources[s]]}

    def evaluate(w,x):
        stock = Counter()
        for s,n in x.items():
            stock[resources[s]] += n
        ready = {}
        for r in order:
            started = 0
            ready[r] = []
            for t,cap in enumerate(i.scenarios[w].post_caps[r]):
                started += cap
                for child,n in inputs[r].items():
                    started = min(started,ready[child][t]//n)
                ready[r].append(started)
            ready[r] = [stock[r]+(0 if t<lag[r] else ready[r][t-lag[r]]) for t in i.post_days]
        losses = [max(0,d-v) for d,v in zip(prefix,ready[final])]
        t = losses.index(max(losses))
        return prefix[-1]-max(losses),sum(losses),t,prefix[t],ready[final][t]
    return evaluate,linear

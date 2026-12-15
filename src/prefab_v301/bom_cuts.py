"""Phase 7B-3 (3)-(8). Exact single-row separation, no solver dependency."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from graphlib import TopologicalSorter
from itertools import accumulate


@dataclass(frozen=True)
class Cut:
    source: tuple  # scenario, day, resource, divisor, lambda, mu, theta numerator/denominator
    z: int
    b: int
    stock: tuple
    rhs: int

    def violation(self, z, b, stock):
        return self.rhs-self.z*z-self.b*b-sum(v*stock.get(s,0) for s,v in self.stock)


def ceil(n,h):
    return -(-n//h)


def separate(source, demand, deficit, credit, groups, z, b, stock, joint):
    """groups maps (due, rounded resource per car) to multiplicity. Integer scaling."""
    _,t,_,_ = source
    remaining = demand-z
    for lam,mu in ([(1,1)] if joint else [(1,0),(0,1)]):
        points = sorted({Fraction(lam+mu*(t-d+1),q) for d,q in groups})
        for theta in points:
            p,f = theta.numerator,theta.denominator
            k = sum(n*max(0,p*q-f*(lam+mu*(t-d+1))) for (d,q),n in groups.items())
            if p*deficit <= f*(lam*remaining+mu*b)+k:
                continue
            row = Cut((*source,lam,mu,p,f),-f*lam,f*mu,
                      tuple((s,p*q) for s,q in credit),p*deficit-f*lam*demand-k)
            if row.violation(z,b,stock)>0:
                return row
    return None


class Resources:
    """Unique unit-output DAG only. All caps charge at start."""
    def __init__(self,i):
        self.i = i
        self.demand = sum(o.quantity for o in i.orders.values())
        prod = {a.outputs[0][0]:a for a in i.activities.values()}
        if (len(prod)!=len(i.activities) or set(prod)!=i.states or
                any(a.outputs!=((s,1),) for s,a in prod.items())):
            raise ValueError('resource cuts require a unique unit producer per state')
        graph = {s:[k for k,q in a.inputs] for s,a in prod.items()}
        order = list(TopologicalSorter(graph).static_order())
        dist = {o.shipment:0 for o in i.orders.values()}
        lead = {}
        for s in reversed(order):
            if s not in dist:
                continue
            a = prod[s]
            length = dist[s]+a.lead
            for r,_ in a.uses:
                lead[r] = min(lead.get(r,length),length)
            for child,_ in a.inputs:
                dist[child] = min(dist.get(child,length),length)
        amounts = {}
        for s in order:
            a = prod[s]
            amounts[s] = Counter(dict(a.uses))
            for child,n in a.inputs:
                for r,q in amounts[child].items():
                    amounts[s][r] += n*q
        self.rows = []
        allowed = sorted(i.terminal.allowed)
        for r in sorted(lead):
            need,groups = Counter(),Counter()
            for o in i.orders.values():
                q = amounts[o.shipment][r]
                if q:
                    groups[o.due,q] += o.quantity
                    need[o.due] += o.quantity*q
            for lot in (*i.opening_lots,*i.history):
                need[lot.day] -= amounts[lot.state][r]*lot.quantity
            credits = [(s,amounts[s][r]) for s in allowed if amounts[s][r]]
            for t,E in enumerate(accumulate(need[d] for d in i.post_days)):
                if E<=0:
                    continue
                for h in sorted({1}|{q for d,q in groups if d<=t}):
                    g = Counter()
                    for (d,q),n in groups.items():
                        if d<=t:
                            g[d,ceil(q,h)] += n
                    credit = tuple((s,ceil(q,h)) for s,q in credits)
                    self.rows.append((t,r,h,E,max(0,t+1-lead[r]),credit,g))
        self.rows.sort(key=lambda row:row[:3])

    def first(self,w,z,b,stock,joint=False):
        prefix = {r:[0,*accumulate(v)] for r,v in self.i.scenarios[w].post_caps.items()}
        for t,r,h,E,end,credit,groups in self.rows:
            deficit = ceil(E-prefix[r][end],h)
            if deficit<=0:
                continue
            row = separate((w,t,r,h),self.demand,deficit,credit,groups,z,b,stock,joint)
            if row:
                return row
        return None

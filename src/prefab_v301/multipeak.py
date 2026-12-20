"""Multi-peak service bounds for shared PRE, START clock, integer thresholds."""
from itertools import accumulate
from .bom_cuts import Cut, Resources, ceil
from .direct_input import START


def separate(lower, misses):
    """Return strongest delay bound, service slope, daily nonnegative weights."""
    H = len(lower)
    if not H or min(lower) < 0 or misses < max(lower):
        raise ValueError("check service feasibility before delay separation")

    rises = sum(max(0,v-(lower[t-1] if t else 0)) for t,v in enumerate(lower))
    if rises<=misses:
        return sum(lower),0,(1,)*H

    def price(lam, recover=False):
        # Given p[t+1]=j, p[t] can be any i>=j-1, with payoff (1+i-j)L[t].
        scores = [0]*(lam+1)
        parents = []
        for loss in lower:
            suffix = [0]*(lam+1)
            best = lam
            for i in range(lam,-1,-1):
                if scores[i]+i*loss >= scores[best]+best*loss:
                    best = i
                suffix[i] = best
            prev = [suffix[max(0,j-1)] for j in range(lam+1)]
            scores = [scores[i]+(1+i-j)*loss for j,i in enumerate(prev)]
            if recover:
                parents.append(prev)
        value = scores[0]-lam*misses
        if not recover:
            return value
        weights = []
        j = 0
        for row in reversed(parents):
            i = row[j]
            weights.append(1+i-j)
            j = i
        return value,lam,tuple(reversed(weights))

    lo,hi = 0,H
    while lo<hi:
        mid = (lo+hi)//2
        if price(mid)<price(mid+1):
            lo = mid+1
        else:
            hi = mid
    return price(lo,True)


class PeakRows:
    """Reuse existing unique-producer resource accounting, without changing old engines."""
    def __init__(self,data):
        if data.clock!=START:
            raise ValueError("requires start-day capacities")
        self.i = data.inst
        self.resources = Resources(self.i)

    def row(self,w,z,stock):
        Q = self.resources.demand
        caps = self.i.scenarios[w].post_caps
        prefix = {r:[0,*accumulate(v)] for r,v in caps.items()}
        L = [0]*len(self.i.post_days)
        selected = [None]*len(L)
        for t,r,h,E,end,credit,groups in self.resources.rows:
            if max(q for d,q in groups)>1:
                continue
            rhs = ceil(E-prefix[r][end],h)
            loss = rhs-sum(n*stock.get(s,0) for s,n in credit)
            if loss>L[t]:
                L[t] = loss
                selected[t] = (rhs,credit)
        tag = (w,'multipeak')
        if max(L)>Q-z:
            rhs,credit = selected[L.index(max(L))]
            return Cut(tag,-1,0,credit,rhs-Q)
        value,m,weights = separate(L,Q-z)
        rhs = -m*Q
        terms = {}
        for weight,item in zip(weights,selected):
            if weight and item:
                intercept,credit = item
                rhs += weight*intercept
                for s,n in credit:
                    terms[s] = terms.get(s,0)+weight*n
        cut = Cut(tag,-m,1,tuple(sorted(terms.items())),rhs)
        if cut.violation(z,value,stock)!=0:
            raise ArithmeticError("stock projection mismatch")
        return cut

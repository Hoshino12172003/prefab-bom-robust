"""Budget theory checks in integer sixteenths. No solver dependencies."""
from collections import Counter
import numpy as np

COSTS = ((20,28),(16,16),(24,16),(32,16),(40,16))


def minimum(n,d,k,q,x,y):
    """Minimum spend, inclusive first and last minimizing g, or infeasible."""
    lo,hi = max(0,2*q-n),min(q,k)
    if q>d or lo>hi:
        return None
    if x<2*y:
        lo = hi
    elif x>2*y:
        hi = lo
    return x*lo+2*y*(q-lo),lo,hi


def values(n,d,k,b,x,y):
    p1 = min(n,d,k,b//x)
    p2 = min(n//2,d,b//(2*y))
    mixed = max((min(d,min(g,k)+min(n-g,(b-x*g)//y)//2)
                 for g in range(1,n) if x*g+y<=b),default=None)
    if x<=2*y:
        bound = b//x if b<x*k else k+(b-x*k)//(2*y)
    else:
        bound = b//(2*y) if b<y*n else (b+(x-2*y)*n)//(2*(x-y))
    return p1,p2,mixed,min(d,n,(n+k)//2,bound)


def vectors(n):
    for g in range(n+1):
        for a in range(n-g+1):
            for b in range(n-g-a+1):
                yield g,a,b


def audit():
    totals = Counter()
    for n in range(31):
        g,a,b = np.array(list(vectors(n))).T
        m = a+b
        for x,y in COSTS:
            fees = x*g+y*m
            cuts = sorted({int(v)+s for v in set(fees) for s in (-1,0,1) if v+s>=0})
            budgets = np.array(cuts)
            totals["inventory_vectors_per_k"] += len(g)
            prior = {}
            for k in reversed(range(36)):
                raw = np.minimum(a+np.minimum(g,k),b+np.minimum(g,k))
                costs = {}
                for q in range(n+1):
                    viable = raw>=q
                    ref = minimum(n,n,k,q,x,y)
                    if viable.any():
                        fee = int(fees[viable].min())
                        opts = g[viable & (fees==fee)]
                        assert ref==(fee,opts.min(),opts.max()) and len(opts)==ref[2]-ref[1]+1
                        costs[q] = fee
                        if k<35:
                            assert fee-prior[q]==(max(0,2*y-x) if k<q else 0)
                            totals["P7_finite_pairs"] += 1
                    else:
                        assert ref is None
                        if q in prior:
                            totals["P7_newly_feasible"] += 1
                    totals["P4_targets"] += 1
                prior = costs
                # Independent vector scoring with a cumulative maximum for each domain.
                observed = []
                for mask in (m==0,g==0,(g>0)&(m>0),g>=0):
                    bins = np.full(cuts[-1]+1,-1,dtype=int)
                    np.maximum.at(bins,fees[mask],raw[mask])
                    observed.append(np.maximum.accumulate(bins)[budgets])
                expected = np.array([[v if v is not None else -1 for v in values(n,n,k,t,x,y)]
                                     for t in cuts]).T
                assert np.array_equal(expected,observed),(n,x,y,k)
                # Demand truncation commutes with maximization. -1 denotes an empty domain.
                o = np.minimum(np.arange(31)[:,None,None],np.array(observed)[None,:,:])
                pure = np.maximum(o[:,0],o[:,1])
                assert np.array_equal(o[:,3],np.maximum(pure,o[:,2]))
                q = pure+1
                threshold = np.array([minimum(n,n,k,t,x,y)[0] if t in costs else cuts[-1]+1
                                      for t in range(n+2)])
                wins = (q<=np.arange(31)[:,None]) & (threshold[q]<=budgets)
                assert np.array_equal(wins,o[:,2]>pure)
                assert np.all(np.diff(o[:,3],axis=1)>=0)
                totals["budget_cases"] += wins.size
                totals["strict"] += int(wins.sum())
                totals["empty_mixed"] += int((o[:,2]<0).sum())
    return dict(totals,mismatches=0,first_failure=None,cost_ticks=COSTS)

"""Exact service projection only. Run with python -B, never -O."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import csv

here = Path(__file__).resolve().parent


def policies(n,k,budget,x,y):
    for g,a,b in product(range(n+1),repeat=3):
        if g+a+b<=n and x*g+y*(a+b)<=budget:
            yield g,a,b,a+min(g,k),b+min(g,k)


def decide(feasible,prior,accuracy):
    # Joint masses avoid division at zero-probability signals.
    weights = [(prior*accuracy,(1-prior)*(1-accuracy)),
               (prior*(1-accuracy),(1-prior)*accuracy)]
    values = []
    sets = []
    for u,v in weights+[(prior,1-prior)]:
        scores = {(g,a,b):u*A+v*B for g,a,b,A,B in feasible}
        values.append(max(scores.values()))
        sets.append({s for s,f in scores.items() if f==values[-1]})
    return sum(values[:2])-values[2], sets


if __name__=='__main__':
    assert __debug__
    data = here.parent/'v301_phase5c2/results.csv'
    with data.open(encoding='utf-8-sig') as src:
        base = [r for r in csv.DictReader(src) if r['policy']=='OPEN']
    assert len(base)==len({(r['budget'],r['k']) for r in base})==80
    checks = positive = 0
    with (here/'frontier.csv').open('w',newline='') as out:
        writer = csv.writer(out)
        writer.writerow('instance budget k floor robust_max g m lower coefficient EVSI_uniform_75 EVSI_prior75_75'.split())
        for r in base:
            B,k = F(r['budget']),int(r['k'])
            P = list(policies(4,k,B,F(5,4),F(7,4)))
            g = min(4,k,B*4//5)
            m = min(4-g,(4*B-5*g)//7)
            best = max(min(p[-2:]) for p in P)
            assert best==g+m//2==int(r['OTD'])
            for eta in range(best+1):
                feas = [p for p in P if min(p[-2:])>=eta]
                l = max(0,eta-g)
                h = m-2*l
                for prior in (F(1,4),F(1,2),F(3,4)):
                    for alpha in (F(1,2),F(2,3),F(3,4),F(9,10),F(1)):
                        gain,sets = decide(feas,prior,alpha)
                        assert gain==h*max(0,alpha-max(prior,1-prior))
                        assert all(any(t[0]==g and sum(t[1:])==m for t in opts) for opts in sets)
                        if alpha<1:
                            assert all(all(min(t[0],k)==g and sum(t[1:])==m for t in opts) for opts in sets)
                        checks += 1
                positive += h>0
                writer.writerow([r['instance'],B,k,eta,best,g,m,l,h,F(h,4),0])
    print(len(base),checks,positive)
    # Independent counterfactual: effective G costs more than a dedicated unit.
    P = list(policies(3,2,3,F(3,2),1))
    for alpha in (F(3,5),F(2,3),F(3,4)):
        opts = decide(P,F(1,2),alpha)[1][0]
        print(alpha,sorted(opts))
        assert opts==({(2,0,0)} if alpha<F(2,3) else {(0,3,0)} if alpha>F(2,3)
                      else {(2,0,0),(0,3,0)})


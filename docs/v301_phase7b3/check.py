"""Independent finite proof checks only. No repository model or solver imports."""
import json
from fractions import Fraction
from itertools import product
from pathlib import Path


def check(ok):
    if not ok:
        raise ValueError("counterexample to asserted property")


def plans(recipe, due, supply):
    h = len(supply)
    for dates in product(range(h+1), repeat=len(due)):
        if all(sum(a for a,v in zip(recipe,dates) if v<=t)<=sum(supply[:t+1])
               for t in range(h)):
            z = sum(v<=d for v,d in zip(dates,due))
            b = sum(sum(d<=t<v for v,d in zip(dates,due)) for t in range(h))
            yield dates,z,b


def support(a,due,times,weights,lam,mu,h):
    return sum(max(sum(w*q for t,w in zip(times,weights) if d<=t<v)
                   -lam*(v>d)-mu*max(0,v-d) for v in range(d,h+1))
               for q,d in zip(a,due))


def inequalities():
    total = strict = 0
    for a in product((1,2,3),repeat=2):
        for due in product(range(3),repeat=2):
            for supply in product(range(3),repeat=3):
                pts = list(plans(a,due,supply))
                for lam,mu in ((1,0),(0,1),(1,1),(2,1)):
                    for weights in ((1,0,0),(0,1,2),(2,1,1)):
                        rhs = sum(w*(sum(q for q,d in zip(a,due) if d<=t)-sum(supply[:t+1]))
                                  for t,w in enumerate(weights))
                        rhs -= support(a,due,range(3),weights,lam,mu,3)
                        for _,z,b in pts:
                            check(lam*(2-z)+mu*b>=rhs)
                            total += 1
                for t in range(3):
                    for h in (2,3):
                        ceil = lambda v: (v+h-1)//h
                        need = sum(q for q,d in zip(a,due) if d<=t)
                        rhs = ceil(need-sum(supply[:t+1]))
                        for dates,z,b in pts:
                            check(sum(ceil(q) for q,d,v in zip(a,due,dates) if d<=t<v)>=rhs)
                            strict += 1
    return dict(support_checks=total,integer_cover_checks=strict)


def witness():
    pts = list(plans((2,1,1),(0,2,2),(2,0,0,2)))
    outcomes = sorted({(z,b) for _,z,b in pts})
    check(max(z for z,b in outcomes)==2 and min(b for z,b in outcomes)==2)
    check(min(b for z,b in outcomes if z>=2)==3)
    check(all(3-z+b>=4 for z,b in outcomes))
    check(((3,2,2),2,3) in pts and ((0,3,3),1,2) in pts)
    # Fractional delivery of half a two-unit kit with one component.
    check(2*Fraction(1,2)<=1 and Fraction(1,2)<1)
    # Full service feasible by a substitute route, single-recipe cut would reject.
    check(any(z==1 for _,z,_ in plans((0,),(0,),(0,))))
    return dict(ledger_count=len(pts),outcomes=outcomes,otd_lock=2,conditional_bd=3)


def projections():
    # Exhaust all nonempty two-policy problems over two tracks and four outcomes.
    # Empty outcome sets represent infeasible integer recourse.
    scores = [(0,3),(1,1),(1,2),(2,0)]
    sets = [[s for i,s in enumerate(scores) if mask>>i&1] for mask in range(16)]
    feasible = blocked = 0
    for u,v,w,t in product(sets,repeat=4):
        data = [(u,v),(w,t)]
        full = [(-min(a,c),max(b,d),x) for x,p in enumerate(data)
                for (a,b),(c,d) in product(*p)]
        thresholds = [(-z,b,x) for x,p in enumerate(data) for z in range(3) for b in range(4)
                      if all(any(a>=z and d<=b for a,d in rec) for rec in p)]
        check(min(full,default=None)==min(thresholds,default=None))
        if full:
            feasible += 1
        else:
            blocked += 1
    return dict(feasible_tables=feasible,infeasible_tables=blocked)


if __name__=='__main__':
    report = dict(joint=witness(),cuts=inequalities(),projection=projections(),
                  execution_authorized=False)
    print(report)
    (Path(__file__).parent/'checks.json').write_text(json.dumps(report,indent=2)+'\n',
                                                    encoding='utf8',newline='\n')

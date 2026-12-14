"""Exact integer witnesses, independent of historical automotive results."""
import csv
from itertools import product
from pathlib import Path
from math import inf

if not __debug__:
    raise RuntimeError('Assertions required')

types = [(2,1,1,2),(3,2,1,3),(1,1,0,1),(3,1,3,2)]


def threshold(items, n, price, q):
    if any(q>d for d,_,_,_ in items):
        return inf, inf
    open_cost = pure = inf
    for g in range(n+1):
        need = [max(0,q-min(k,g//u)) for _,u,k,_ in items]
        if g+sum(z*p[1] for z,p in zip(need,items))>n:
            continue
        total = g*price+sum(z*p[3] for z,p in zip(need,items))
        open_cost = min(open_cost,total)
        if not g or not any(need):
            pure = min(pure,total)
    return open_cost,pure


def witness(items,n,price):
    # Domain 0 = pure, 1 = strict. Explicitly try every POST action in each surviving branch.
    for g in range(n+1):
        for a in product(*(range(n//u+1) for _,u,_,_ in items)):
            if g+sum(z*p[1] for z,p in zip(a,items))>n:
                continue
            cost = price*g+sum(z*p[3] for z,p in zip(a,items))
            service = min(max(min(d,z+y) for y in range(k+1) if u*y<=g)
                          for z,(d,u,k,_) in zip(a,items))
            yield cost,service,bool(g and sum(a))


def audit():
    rows = []
    targets = checks = positive = 0
    for size in (2,3):
        for ids in product(range(4),repeat=size):
            items = [types[j] for j in ids]
            for n,price in product(range(7),(1,2)):
                tab = list(witness(items,n,price))
                intervals = []
                bounds = []
                for q in range(1,max(p[0] for p in items)+2):
                    lo,hi = threshold(items,n,price,q)
                    for pure,expect in enumerate((lo,hi)):
                        assert min((c for c,v,h in tab if v>=q and not (pure and h)),default=inf)==expect
                    bounds.append((lo,hi))
                    targets += 1
                    if lo<hi:
                        intervals.append((lo,hi))
                for b in sorted({c for c,_,_ in tab}):
                    best = max(v for c,v,h in tab if c<=b)
                    base = max(v for c,v,h in tab if c<=b and not h)
                    assert (best>base)==any(l<=b<r for l,r in intervals)
                    checks += 1
                positive += bool(intervals)
                rows.append((''.join(map(str,ids)),n,price,str(bounds),str(intervals)))
    with Path(__file__).with_name('thresholds.csv').open('w',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['type_ids','N','price_G','open_pure_by_q','unmerged_intervals'])
        w.writerows(rows)
    print('designs',len(rows),'targets',targets,'budgets',checks,'positive designs',positive)


def controls():
    for due,cap in product((0,1),repeat=2):
        # Day 1 close, unfilled accrues through day 1.
        def replay(oem):
            delivered = bd = on = 0
            for day in (0,1):
                if day >= due and (oem or (day and cap)):
                    delivered = 1
                    on = max(on,int(day==due))
                bd += int(day>=due and not delivered)
            return on, bd
        assert replay(False)=={
            (0,0):(0,2),(0,1):(0,1),(1,0):(0,1),(1,1):(1,0)}[due,cap]
        assert replay(True)==(1,0)   # OEM stock available at opening
    # Coactive branches cannot both consume the same single unit.
    assert max(min(a,b) for a,b in product((0,1),repeat=2) if a+b<=1)==0
    for p,t in product(range(6),repeat=2):
        for delta in range(6):
            assert min(p+delta,t)-min(p,t)==min(delta,max(t-p,0))
            assert (p<t and p+delta>t)==(0<t-p<delta)
    print('position controls 4, coactive counterexample 1, masking comparisons 216')


if __name__=='__main__':
    controls()
    audit()

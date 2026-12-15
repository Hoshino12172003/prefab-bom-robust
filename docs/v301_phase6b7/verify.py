"""Cross-check target-budget bands against direct action enumeration."""
from ast import literal_eval
from collections import Counter
from functools import lru_cache
from itertools import product
import csv
from shared import D, explicit, stocks

if not __debug__:
    raise RuntimeError('Assertions required')


@lru_cache(None)
def profile(s):
    k,h,i,j=s
    return tuple(explicit((2,2),x,((k,i,i),(h,j,j))) for x in stocks)


def bands(a,b):
    # Minimum budget to secure q and backlog <= h simultaneously.
    rows = [(min(u[0],v[0]),max(u[1],v[1]),g+2*(i+j),not g or not(i+j))
            for (g,i,j),u,v in zip(stocks,profile(a),profile(b))]
    def minimum(q,h,pure=False):
        return min((c for z,d,c,p in rows if z>=q and d<=h and (p or not pure)),default=9)
    primary,secondary = set(),set()
    for q in range(5):
        left = minimum(q,8)
        right = minimum(q+1,8)
        match = minimum(q,8,True)
        primary.update(range(left,min(right,match)))
        for h in range(9):
            secondary.update(range(max(match,minimum(q,h)),min(right,minimum(q,h,True))))
    assert primary.isdisjoint(secondary)
    return primary,secondary


def main():
    # Marginal service from binding cuts only, without computing next-state flows.
    edges = 0
    for s in product(range(3),repeat=4):
        k,h,i,j = s
        for g,a,b in stocks:
            if g+a+b>=4:
                continue
            u,v = max(2-a,0),max(2-b,0)
            before = profile(s)[stocks.index((g,a,b))]
            gains = []
            for days in [[(k,i)],[(k,i),(h,j)]]:
                one = sum(min(t,r) for t,r in days)
                cuts = [g,u+v,u+one,v+one,sum(min(t,2*r) for t,r in days)]
                tight = [c==min(cuts) for c in cuts]
                gains.append([g<min(cuts[1:]),u>0 and not(tight[1] or tight[2]),v>0 and not(tight[1] or tight[3])])
            for z in range(3):
                nxt = tuple(t+(m==z) for m,t in enumerate((g,a,b)))
                after = profile(s)[stocks.index(nxt)]
                assert after==(before[0]+gains[0][z],before[1]-gains[0][z]-gains[1][z])
                edges+=1
    print('marginal checks',edges)
    last = None
    pairs = set()
    checks,unique,proper = Counter(),Counter(),Counter()
    with (D/'panels.csv').open() as stream:
        for row in csv.DictReader(stream):
            a,b = literal_eval(row['s1']),literal_eval(row['s2'])
            if last!=(a,b):
                primary,secondary = bands(a,b)
                last = a,b
            budget = int(row['B'])
            kind = row['class']
            assert (kind=='primary')==(budget in primary)
            assert (kind=='secondary')==(budget in secondary)
            checks[kind]+=1
            u,v = sorted((profile(a),profile(b)))
            key = u,v,budget
            if key not in pairs:
                pairs.add(key)
                unique[kind]+=1
                def dominates(x,y):
                    return all(p>=r and q<=s for (p,q),(r,s) in zip(x,y))
                if not dominates(u,v) and not dominates(v,u):
                    proper[kind]+=1
    assert sum(checks.values())==29160
    print('raw, distinct response pairs, incomparable distinct pairs',checks,unique,proper)


if __name__=='__main__':
    main()

"""Two products simultaneously require the same stock; all quantities integer."""
from collections import Counter
from itertools import combinations, product
from pathlib import Path
import csv
import json

D = Path(__file__).resolve().parent
stocks = [x for x in product(range(5),repeat=3) if sum(x)<=4]
pairs = list(product(range(3),repeat=2))


def cut(d,x,cal):
    g,a,b = x
    u,v = max(d[0]-a,0),max(d[1]-b,0)
    def rank(prefix):
        return sum(d)-u-v+min(g,u+v,
            u+sum(min(k,j) for k,i,j in prefix),
            v+sum(min(k,i) for k,i,j in prefix),
            sum(min(k,i+j) for k,i,j in prefix))
    q = rank(cal[:1])
    return q,2*sum(d)-q-rank(cal)


def explicit(d,x,cal):
    g,a,b = x
    options = [[(l,r) for l,r in pairs if l+r<=k and l<=i and r<=j] for k,i,j in cal]
    outcomes = set()
    for (l,r),(s,t) in product(*options):
        if l+r+s+t<=g:
            q = min(d[0],a+l)+min(d[1],b+r)
            final = min(d[0],a+l+s)+min(d[1],b+r+t)
            outcomes.add((q,2*sum(d)-q-final))
    target = max(q for q,h in outcomes), min(h for q,h in outcomes)
    assert target in outcomes
    return target


def test():
    count = 0
    for d in product(range(1,4),repeat=2):
        for cal in product(list(product(range(3),repeat=3)),repeat=2):
            for x in stocks:
                assert explicit(d,x,cal)==cut(d,x,cal)
                count += 1
    print('flow checks',count)


def main():
    if not __debug__:
        raise RuntimeError('assertions required')
    test()
    prices = {x:x[0]+2*sum(x[1:]) for x in stocks}
    outcomes = {s:{x:cut((2,2),x,((k,i,i),(h,j,j))) for x in stocks}
                for s in product(range(3),repeat=4) for k,h,i,j in [s]}
    counts = Counter(OTD_budget_strict=0,BD_budget_strict=0,OTD_edge_strict=0)
    first = {}
    def record(key,evidence):
        counts[key]+=1
        first.setdefault(key,evidence)
    with (D/'panels.csv').open('w',newline='') as out:
        writer = csv.writer(out,lineterminator='\n')
        writer.writerow('s1 s2 B open pure mixed class open_count OTD_union BD_union'.split())
        for a,b in combinations(outcomes,2):
            scores, masks = {}, {}
            for x in stocks:
                y = [outcomes[a][x],outcomes[b][x]]
                z = min(v[0] for v in y),max(v[1] for v in y)
                scores[x] = (-z[0],z[1],prices[x])
                masks[x] = tuple(sum(1<<j for j,v in enumerate(y) if v[h]==z[h]) for h in (0,1))
            for x in stocks:
                if sum(x)==4:
                    continue
                for j in range(3):
                    next_x = tuple(n+(i==j) for i,n in enumerate(x))
                    for h,key in enumerate(('OTD','BD')):
                        u,v = masks[x][h],masks[next_x][h]
                        kind = 'same' if u==v else 'tie' if u&v else 'strict'
                        record(key+'_edge_'+kind,(a,b,x,next_x,u,v,scores[x],scores[next_x]))
            previous = None
            for B in range(9):
                feasible = [x for x in stocks if prices[x]<=B]
                pure = min(scores[x] for x in feasible if not x[0] or not sum(x[1:]))
                mixed = min((scores[x] for x in feasible if x[0] and sum(x[1:])),default=None)
                best = min(scores[x] for x in feasible)
                opt = [x for x in feasible if scores[x]==best]
                assert best==(min(pure,mixed) if mixed else pure)
                kind = next((key for h,key in enumerate(('primary','secondary','cost')) if best[h]!=pure[h]),'equal')
                record(kind,(a,b,B,best,pure,mixed,opt))
                union = tuple(sum(1<<j for j in range(2) if any(masks[x][h]&(1<<j) for x in opt)) for h in (0,1))
                if previous:
                    old,prior = previous
                    for h,key in enumerate(('OTD','BD')):
                        if not (old[h]&union[h]):
                            record(key+'_budget_strict',(a,b,B-1,B,prior,opt,old,union))
                previous = union,opt
                writer.writerow((a,b,B,best,pure,mixed or 'INFEASIBLE',kind,len(opt),*union))
    print(counts)
    (D/'witnesses.json').write_text(json.dumps(dict(counts=counts,first=first),indent=1)+'\n',encoding='utf8',newline='')


if __name__=='__main__':
    main()

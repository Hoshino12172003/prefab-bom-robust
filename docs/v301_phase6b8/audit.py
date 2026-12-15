"""Independent forward-state enumeration; no previous module or solver imported."""
import csv
import hashlib
import json
from ast import literal_eval
from collections import Counter
from itertools import combinations, product
from pathlib import Path

if not __debug__:
    raise RuntimeError('assertions required')
D = Path(__file__).resolve().parent
OLD = D.parent/'v301_phase6b7'
stocks = [(g,a,b) for g in range(5) for a in range(5-g) for b in range(5-g-a)]
A,B = (1,1,1,1),(2,0,1,0)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def profile(x,s,d=(2,2)):
    g,a,b = x
    remaining = (max(0,d[0]-a),max(0,d[1]-b))
    states = {(g,remaining,None,0)}
    for t in (0,1):
        nxt = set()
        for units,(u,v),first,loss in states:
            for i in range(min(units,s[t],s[t+2],u)+1):
                for j in range(min(units-i,s[t]-i,s[t+2],v)+1):
                    left = (u-i,v-j)
                    nxt.add((units-i-j,left,first if t else sum(d)-sum(left),loss+sum(left)))
        states = nxt
    points = {(q,h) for _,_,q,h in states}
    best = max(q for q,h in points),min(h for q,h in points)
    assert best in points
    return best


def score(x,scenarios):
    return (-min(y[0] for y in scenarios),max(y[1] for y in scenarios),2*sum(x)-x[0])


def tasks():
    for domain in ['Open','G','Dedicated','Strict']:
        pool = {}
        for x in stocks:
            g,a,b=x
            if not {'Open':True,'G':a+b==0,'Dedicated':g==0,'Strict':g>0 and a+b>0}[domain]:
                continue
            z = score(x,[profile(x,s) for s in (A,B)])
            if z[2]<=4:
                pool[x]=z
        val = min(pool.values())
        yield dict(domain=domain,budget=4,fixed=None,tracks=[A,B],target=[-val[0],*val[1:]],
                   allowed=[x for x in pool if pool[x]==val])
    for x,s in product([(2,0,1),(2,0,2)],(A,B)):
        yield dict(domain='Fixed',budget=None,fixed=x,tracks=[s],target=profile(x,s),allowed=[x])


def audit():
    for line in (OLD/'SHA256SUMS.txt').read_text().splitlines():
        h,p = line.split('  ')
        assert sha(D.parents[1]/p)==h
    vals = {s:[profile(x,s) for x in stocks] for s in product(range(3),repeat=4)}
    seen = set()
    counts = Counter()
    last = {}
    for row in csv.DictReader((OLD/'panels.csv').read_text().splitlines()):
        a,b = map(literal_eval,(row['s1'],row['s2']))
        budget = int(row['B'])
        assert a<b and 0<=budget<=8 and (a,b,budget) not in seen
        seen.add((a,b,budget))
        candidates = {}
        for j,x in enumerate(stocks):
            z = score(x,[vals[a][j],vals[b][j]])
            if z[2]<=budget:
                candidates[j]=z
        pure = [j for j in candidates if not stocks[j][0] or not sum(stocks[j][1:])]
        mixed = set(candidates).difference(pure)
        v = min(candidates.values())
        base = min(candidates[j] for j in pure)
        assert v==literal_eval(row['open']) and base==literal_eval(row['pure'])
        assert (str(min(candidates[j] for j in mixed)) if mixed else 'INFEASIBLE')==row['mixed']
        tied = [j for j in candidates if candidates[j]==v]
        assert len(tied)==int(row['open_count'])
        key = next((k for k,y,w in zip(('primary','secondary','cost'),v,base) if y<w),'equal')
        assert key==row['class']
        counts[key]+=1
        for h,field in enumerate(('OTD_union','BD_union')):
            union = sum(bit for bit,s in [(1,a),(2,b)] if any(vals[s][j][h]==abs(v[h]) for j in tied))
            assert union==int(row[field])
            if budget:
                assert union & last[a,b,budget-1,h]
            last[a,b,budget,h]=union
    assert len(seen)==29160
    switches = [0,0]
    for a,b in combinations(vals,2):
        for j,x in enumerate(stocks):
            for t in range(3):
                if sum(x)==4:
                    break
                k=stocks.index(tuple(n+int(i==t) for i,n in enumerate(x)))
                for h in (0,1):
                    delta = lambda i: vals[a][i][h]-vals[b][i][h]
                    switches[h]+=int(delta(j)*delta(k)<0)
    assert switches==[0,80]
    print(counts,switches)
    print(json.dumps(list(tasks())))


if __name__=='__main__':
    audit()

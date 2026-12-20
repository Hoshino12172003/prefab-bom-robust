import csv
from collections import Counter
from itertools import accumulate, product
from pathlib import Path
import sys
from unittest.mock import patch

from bounds import bounds,cascade
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'src'))
from prefab_v301 import benchmark_c as c
from prefab_v301.verification import replay


def exact():
    due = [0,2,3]
    D = [1,1,2,3]
    routes = [(sum(t<=d for t,d in zip(y,due)),sum(max(0,t-d) for t,d in zip(y,due)),
               [sum(t<=i for t in y) for i in range(4)]) for y in product(range(5),repeat=3)]
    for n in (1,2):
        for flows in product(list(product(range(2),repeat=4)),repeat=n):
            cells = []
            for stock in product(range(2),repeat=n):
                A = list(map(min,zip(*(list(accumulate(f,initial=x))[1:] for f,x in zip(flows,stock)))))
                valid = [(z,b) for z,b,v in routes if all(x<=y for x,y in zip(v,A))]
                Z,area,first,joint = bounds(D,A,3)
                z,b = min(valid,key=lambda v:(-v[0],v[1]))
                assert Z==z and area<=first<=joint<=b
                floor = [bounds(D,A,3,k)[3] for k in range(4)]
                assert all(v>=floor[k] for k,v in valid)
                cells.append((stock,A,valid,Z,area,first,joint,b,floor))
            # Common slope m, stock coefficients one per kit. Intercept over all states.
            for m in range(5):
                intercept = min(sum(s)+min(x-m*k for k,x in enumerate(f)) for s,*_,f in cells)
                for s,_,valid,*_ in cells:
                    assert all(v+sum(s)>=intercept+m*k for k,v in valid)
            for s,A,v,Z,l,p,j,b,_ in cells:
                yield dict(branches=n,receipts=str(flows),stock=str(s),paths=len(v),z=Z,
                           area=l,first=p,joint=j,exact_bd=b)


def schedule(i):
    # Backward unit BOM traversal. Admit each VIN only if every dated operation fits.
    prod = {a.outputs[0][0]:a for a in i.activities.values()}
    def expand(s,t,n,x):
        a = prod[s]
        t -= a.lead
        x[t,a.id] += n
        for k,q in a.inputs:
            expand(k,t,n*q,x)
    for o in sorted(i.orders.values(),key=lambda o:(o.due,o.id)):
        x = Counter()
        expand(o.shipment,o.due,1,x)
        load = Counter()
        for (t,key),q in x.items():
            for r,u in i.activities[key].uses:
                load[t,r] += q*u
        yield o,x,load


def panels():
    classes = {k:dict(v,seed_base=v['seed_base']+20000) for k,v in c.SPEC['classes'].items()}
    with patch.dict(c.SPEC,classes=classes,dataset='C-holdout-7A'):
        for size,rep in product('SML',range(1,4)):
            row = c.draw(size,rep)
            row['id'] = 'H-'+row['id'][2:]
            base,_,_,ref,load = c.network(row)
            scenes,_ = c.shocks(row,base,load)
            data = c.compile_panel(base,scenes,32)
            i = data.inst
            digest = data.identity()
            D = [sum(o.quantity for o in i.orders.values() if o.due<=t) for t in i.post_days]
            plans = list(schedule(i))
            for w,scene in i.scenarios.items():
                x,y,used = Counter(),Counter(),Counter()
                for o,plan,loads in plans:
                    n = min(o.quantity,min((scene.post_caps[r][t]-used[t,r])//v
                                            for (t,r),v in loads.items()))
                    if n:
                        y[o.due,o.id] = n
                        x.update({k:q*n for k,q in plan.items()})
                        used.update({k:q*n for k,q in loads.items()})
                for name,prep in [('zero',{}),('reference',ref)]:
                    stock = c.replay(i,'PRE',prep,{}).terminal
                    tr = replay(i,'POST',x,y,scenario=w,protection=stock)
                    A = cascade(row,scene.post_caps,stock,i.post_days)
                    Z,l,p,j = bounds(D,A,D[-1])
                    assert tr.on_time<=Z and l<=p<=j
                    assert bounds(D,A,D[-1],tr.on_time)[3]<=tr.backlog_vehicle_days
                    assert all(sum(q for (d,_),q in y.items() if d<=t)<=a for t,a in enumerate(A))
                    yield dict(network=row['id'],seed=row['seed'],identity=digest,scenario=w,
                               prep=name,Q=D[-1],z_upper=Z,area=l,first=p,joint=j,
                               witness_z=tr.on_time,witness_bd=tr.backlog_vehicle_days)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    for name,fn in [('tiny',exact),('holdout',panels)]:
        rows = list(fn())
        with (HERE/(name+'.csv')).open('w',newline='') as f:
            out = csv.DictWriter(f,fieldnames=list(rows[0]))
            out.writeheader()
            out.writerows(rows)
        print(name,len(rows),sum(r.get('paths',0) for r in rows))

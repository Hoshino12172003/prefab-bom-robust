from collections import Counter

from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v301_phase7b6e'))
from full import ROOT,full, require, FROZEN
from history_screen import producer,T1,PACK

def envelope(i,w,up,raw,t1,oem):
    make,ship=producer(i,T1),producer(i,PACK)
    parts=dict(make.inputs)
    line=producer(i,next(iter(parts)))
    buy=producer(i,line.inputs[0][0])
    cap=i.scenarios[w].post_caps
    def limit(a,t):
        return cap[a.uses[0][0]][t]
    due=Counter()
    for o in i.orders.values():
        if dict(o.required_inputs).get(PACK):
            due[o.due]+=o.quantity
    demand=0
    total=sum(o.quantity for o in i.orders.values())
    lag=Counter()
    for l in (*i.opening_lots,*i.history):
        lag[l.day,l.state]+=l.quantity
    series=[]
    for t in i.post_days:
        demand+=due[t]
        raw+=sum(lag[t,s] for s in parts)
        t1+=lag[t,T1]
        oem+=lag[t,PACK]
        loss=max(0,demand-oem)
        series.append((demand,oem,loss))
        up+=limit(buy,t)
        n=min(up,limit(line,t))
        up-=n
        lag[t+line.lead,next(iter(parts))]+=n
        made=min(raw//sum(parts.values()),limit(make,t))
        raw-=made*sum(parts.values())
        lag[t+make.lead,T1]+=made
        sent=min(t1,limit(ship,t))
        t1-=sent
        lag[t+ship.lead,PACK]+=sent
    return total-max(v[2] for v in series),sum(v[2] for v in series),series
from prefab_v301.bom_cuts import Cut



def derive(data):
    require(data.identity()==FROZEN['Full']['identity'],'U14 BASE only')
    i=data.inst
    total=sum(o.quantity for o in i.orders.values())
    parts=dict(producer(i,T1).inputs)
    units=sum(parts.values())
    link=producer(i,next(iter(parts)))
    price=producer(i,link.inputs[0][0]).pre_cost
    limit=int(i.budget//price)
    credit=tuple((s,1) for s in sorted(parts))+((T1,units),(PACK,units))
    grid=[]
    for r in range(limit+1):
        for a in range(r//units+1):
            for y in range(a+1):
                z,b,path=envelope(i,'P_HIGH',limit-r,r-a*units,a-y,y)
                grid.append((r,a-y,y,z,b,path))
    ceiling=max(v[3] for v in grid)
    best=min(grid,key=lambda v:v[4])
    losses=[v[2] for v in best[5]]
    anchor=losses.index(max(losses))
    days=[t for t in range(anchor) if losses[t]<max(losses[:t+1])]
    lifted=[]
    for r,x,y,z,b,path in grid:
        loss=[v[2] for v in path]
        bound=b+sum(max(loss[:t+1])-loss[t]-(total-ceiling-loss[anchor]) for t in days)
        lifted.append((r,x,y,z,b,bound))
    # Globally valid rows in the existing master convention. Never apply to a single-track oracle.
    def row(name,z,b,stock,rhs):
        return Cut(('P_HIGH',anchor,name,1,0,0,1,1),z,b,stock,rhs)
    k=len(days)
    cost=min(lifted,key=lambda v:v[-1])[-1]
    rows=[row('reach',-1,0,(),-ceiling),
          row('area',0,1,(),best[4]),
          row('joint',-k,1,(),cost-k*ceiling),
          row('stock',-k,1,credit,min(r+v for r,_,_,_,_,v in lifted)-k*ceiling)]
    return rows,lifted,days,best[5]

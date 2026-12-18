"""Offline sufficient conditions for the frozen C-S-01 panel. No optimizer."""
from collections import Counter
from pathlib import Path
import csv
import sys
from functools import lru_cache
from prefab_v301.benchmark_c import load
from prefab_v301.verification import replay, zero_order
from prefab_v301.adapter import InputError

OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent/'v301_phase7b5b2'))
from screen import screen


def first_wave(i,late):
    # Delay the last units in ID order. All other waves remain JIT.
    prod={s:a for a in i.activities.values() for s,_ in a.outputs}
    x,y=Counter(),Counter()
    def emit(s,t):
        a=prod[s]
        t-=a.lead
        x[t,a.id]+=1
        for part,q in a.inputs:
            for _ in range(q):
                emit(part,t)
    for o in sorted(i.orders.values(),key=lambda o:o.id):
        for _ in range(o.quantity):
            day=o.due
            if day==6 and late:
                day+=1
                late-=1
            emit(o.shipment,day)
            y[day,o.id]+=1
    return x,y


def margins(i,x,y):
    """Event peaks plus a local PRE bound from embodied activity cost."""
    prod={s:a for a in i.activities.values() for s,_ in a.outputs}
    @lru_cache(None)
    def cost(s):
        a=prod[s]
        return a.pre_cost+sum(q*cost(p) for p,q in a.inputs)
    buckets={s:[s] for s in i.states}
    buckets.update({n:[s for s in i.states if s[0]==n] for n in i.nodes})
    peak=Counter()
    stock=Counter()
    def observe():
        for key,states in buckets.items():
            peak[key]=max(peak[key],sum(stock[s] for s in states))
    rank={k:j for j,k in enumerate(zero_order(i))}
    arrivals={t:Counter() for t in i.post_days}
    for t in i.post_days:
        stock.update(arrivals[t])
        observe()
        for k in sorted((k for d,k in x if d==t),key=lambda k:rank.get(k,len(rank))):
            a=i.activities[k]
            for s,q in a.inputs:
                stock[s]-=x[t,k]*q
            for s,q in a.outputs:
                (stock if not a.lead else arrivals[t+a.lead])[s]+=q*x[t,k]
            if not a.lead:
                observe()
        for (d,k),q in y.items():
            if d==t:
                stock[i.orders[k].shipment]-=q
    for key,states in buckets.items():
        prices=[cost(s) for s in states if s in i.terminal.allowed]
        extra=int(i.budget/min(prices)) if prices else 0
        yield str(key),peak[key],extra,peak[key]+extra


def main():
    i=load('C-S-01',128).inst
    assert i.budget<16 and i.scenarios['W119'].post_caps['I0'][0]==0
    full=screen(i)
    rows=[]
    caps=[]
    for w in i.scenarios:
        candidates=[full[w]] if w in full else [first_wave(i,d) for d in range(18)]
        for x,y in candidates:
            try:
                tr=replay(i,'POST',x,y,scenario=w,protection={})
            except InputError:
                continue
            if tr.on_time<59 or tr.backlog_vehicle_days>17:
                continue
            bounds=list(margins(i,x,y))
            assert max(v[-1] for v in bounds)<=min(*i.node_caps.values(),*i.state_caps.values())
            caps.extend((w,*v) for v in bounds)
            rows.append((w,'FULL' if w in full else 'PARTIAL',tr.on_time,tr.backlog_vehicle_days,max(v[-1] for v in bounds)))
            break
        else:
            rows.append((w,'KEEP','','',''))
    for name,head,data in [('panel','scenario status OTD BD uniform_cap_sufficient',rows),('storage','scenario bucket peak extra sufficient',caps)]:
        with (OUT/(name+'.csv')).open('w',newline='') as f:
            csv.writer(f).writerows([head.split(),*sorted(data)])
    print([r for r in rows if r[1]!='FULL'])
    print(min(i.node_caps.values()),max(v[-1] for v in caps))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    main()

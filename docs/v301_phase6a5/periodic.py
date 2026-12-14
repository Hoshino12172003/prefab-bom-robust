"""A-BAL42-V2: circular normal schedule. No optimization."""
from collections import Counter,defaultdict
from dataclasses import replace
from pathlib import Path
import csv,sys,json
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent/'v301_phase6a4'))
from generate import expand, risks, Lot, validate_instance, replay, fingerprint, C
from prefab_v301.verification import zero_order


def save(name,rows):
    with (OUT/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def build():
    u=expand(42)
    prod={a.outputs[0][0]:a for a in u.activities.values()}
    assert len(prod)==len(u.activities) and all(len(a.outputs)==1 and a.outputs[0][1]==1 for a in prod.values())
    cycle=Counter()
    demand=Counter()
    def emit(s,t,n):
        a=prod[s]
        start=t-a.lead
        if a.lead in (20,23):
            start-=(start-6)%7
        cycle[start%14,a.id]+=n
        for x,q in a.inputs:
            emit(x,start,n*q)
    for o in u.orders.values():
        if o.due>=14: continue
        for s,q in o.required_inputs:
            demand[o.due,s]+=q*o.quantity
            if s[1]!='BEV':
                emit(s,o.due,q*o.quantity)
    total=sum(demand[t,('zp7','BEV')] for t in range(14))
    assert total==3003
    for t in range(14):
        emit(('zp7','BEV'),t,(t+1)*total//14-t*total//14)
    # Same-day zero-lead production precedes withdrawals. No nonfinal state
    # has a same-day producer after one of its consumers.
    net=defaultdict(Counter)
    for (t,k),n in cycle.items():
        a=u.activities[k]
        for s,q in a.outputs: net[(t+a.lead)%14][s]+=q*n
        for s,q in a.inputs: net[t][s]-=q*n
    for (t,s),q in demand.items():
        net[t][s]-=q
    balance=Counter()
    initial=Counter()
    for t in range(14):
        balance.update(net[t])
        for s,q in balance.items(): initial[s]=max(initial[s],-q)
    assert not any(balance.values())
    opening=tuple(Lot('CYCLE:'+str(s),s,q,0,'opening') for s,q in initial.items() if q)
    history=[]
    starts={}
    loads=Counter()
    for (phase,k),n in cycle.items():
        a=u.activities[k]
        for t in range(phase-28,42,14):
            if t<0:
                if t+a.lead>=0:
                    history.append(Lot(f'CYCLE:{t}:{k}',a.outputs[0][0],n,t+a.lead,'history'))
            else: starts[t,k]=n
    deliveries={}
    for o in u.orders.values():
        starts[o.due,o.assembly]=deliveries[o.due,o.id]=o.quantity
    for (t,k),n in starts.items():
        for r,q in u.activities[k].uses: loads[t,r]+=n*q
    caps={r:tuple(max(q,loads[t%14,r]) for t,q in enumerate(v)) for r,v in u.post_nominal_caps.items()}
    plan=tuple(replace(p,quantity=max(p.quantity,sum(starts.get((p.day,k),0) for k in p.activities))) for p in u.plan)
    b=replace(u,experiment_id='A-BAL42-V2',opening_lots=opening,history=tuple(history),
              post_nominal_caps=caps,scenarios=risks(caps),plan=plan,
              experiment_sha256=fingerprint([u.experiment_sha256,'periodic-v2',sorted(cycle.items()),caps]))
    validate_instance(b)
    return u,b,cycle,starts,deliveries,loads


def verify(b,starts,deliveries):
    tr=replay(b,'POST',starts,deliveries,scenario='NR',protection={})
    assert (tr.on_time,tr.backlog_vehicle_days,tr.terminal_unfilled)==(84000,0,0)
    # Independent forward ledger with three cycle cuts and a run-off tail.
    pos=Counter({l.state:l.quantity for l in b.opening_lots})
    first=pos.copy()
    pipe=defaultdict(Counter)
    for l in b.history: pipe[l.day][l.state]+=l.quantity
    def pending(t):
        return {(d-t,s):q for d,v in pipe.items() if d>=t for s,q in v.items() if q}
    initial=pending(0)
    rows=[]
    rank={k:j for j,k in enumerate(zero_order(b))}
    for t in b.post_days:
        before=pos.copy()
        incoming=pipe.pop(t,Counter())
        pos.update(incoming)
        made=Counter()
        used=Counter()
        for k in sorted((k for day,k in starts if day==t),key=lambda k:rank.get(k,len(rank))):
            a=b.activities[k]
            n=starts[t,k]
            for s,q in a.inputs:
                used[s]+=n*q
                pos[s]-=n*q
                assert pos[s]>=0
            for s,q in a.outputs:
                if a.lead: pipe[t+a.lead][s]+=q*n
                else:
                    pos[s]+=q*n
                    made[s]+=q*n
        for (day,oid),q in deliveries.items():
            if day==t: pos[b.orders[oid].shipment]-=q
        for s in sorted(b.states-b.finished_states.keys()):
            assert pos[s]==before[s]+incoming[s]+made[s]-used[s]>=0
            rows.append(dict(day=t,node=s[0],sku=s[1],opening=before[s],arrival=incoming[s],
                             instant=made[s],used=used[s],holding_units=pos[s],protective=0,
                             pending=sum(v[s] for v in pipe.values())))
        if t in (13,27,41):
            assert pos==first and pending(t+1)==initial
    assert not pending(65) and dict(+pos)==tr.terminal
    return rows


if __name__=='__main__':
    u,b,cycle,starts,delivery,loads=build()
    rows=verify(b,starts,delivery)
    save('ledger.csv',rows)
    resources=[]
    for r,cap in b.post_nominal_caps.items():
        v=cap[:14]
        old=u.post_nominal_caps[r][:14]
        resources.append(dict(resource=r,load=sum(loads[t,r] for t in range(14)),old=sum(old),new=sum(v),
            average=sum(loads[t,r] for t in range(14))/sum(v),
            peak=max(loads[t,r]/v[t] for t in range(14) if v[t]),
            multiplier=sum(v)/sum(old),peak_multiplier=max(v)/max(old)))
    save('resources.csv',resources)
    save('cycle.csv',[dict(phase=t,activity=k,qty=n,completion=t+b.activities[k].lead) for (t,k),n in sorted(cycle.items())])
    save('boundary.csv',[vars(l) for l in b.opening_lots+b.history])
    save('plan.csv',[dict(row=p.source,old=p.quantity,new=q.quantity) for p,q in zip(u.plan,b.plan) if p.quantity!=q.quantity])
    print(len(b.opening_lots),len(b.history),len(rows),sum(x.quantity!=y.quantity for x,y in zip(u.plan,b.plan)))
    print([(l.state,l.quantity) for l in b.opening_lots if 'battery' in str(l.state) or 'BEV' in str(l.state)])
    print([(w,sum(loads[t,r]>v[t] for r,v in s.post_caps.items() for t in range(42))) for w,s in b.scenarios.items()])

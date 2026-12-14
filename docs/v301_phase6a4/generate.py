"""Phase 6A-4. Deterministic overlays, no solver."""
from collections import Counter, defaultdict
from dataclasses import replace
from graphlib import TopologicalSorter
from pathlib import Path
from fractions import Fraction
import csv
import json
import hashlib
from prefab_v301.adapter import Lot, compile_instance, load_candidate, fingerprint
from prefab_v301.verification import validate_instance, replay

OUT=Path(__file__).parent
C=load_candidate('A')
assert not C.data['execution_authorized']
BASE=compile_instance(C,'BASE','unrestricted')
assert BASE.input_sha256=='eaaa96c2d50075bab048c02caec10bb2477a459c92cad8521f9d7d62b0b2fa23'
events={e['event_id']:e for e in C.data['risk_catalogs']['H37_D0_R2']['events']}


def risks(caps):
    panel={}
    for w,s in BASE.scenarios.items():
        v=dict(caps)
        for name in s.events:
            e=events[name]
            r=e['resource']
            ratios=e['availability_ratio_exact_by_day']
            v[r]=tuple(int(q*Fraction(*ratios[t])) if t<len(ratios) else q
                       for t,q in enumerate(caps[r]))
        panel[w]=replace(s,post_caps=v,rhs_sha256=fingerprint(v))
    return panel


def expand(T):
    assert T in (14,28,42,56)
    H=T+23
    orders=dict(BASE.orders)
    acts=dict(BASE.activities)
    finished=dict(BASE.finished_states)
    limits=dict(BASE.state_caps)
    for j in range(1,T//14):
        prefix=f'SYN{j}:'
        for o in BASE.orders.values():
            aid=prefix+o.assembly
            oid=prefix+o.id
            state=('zp8',oid)
            orders[oid]=replace(o,id=oid,assembly=aid,shipment=state,due=o.due+14*j,
                                members=tuple(prefix+v for v in o.members))
            acts[aid]=replace(acts[o.assembly],id=aid,order_id=oid,outputs=((state,1),))
            finished[state]=replace(finished[o.shipment],owner_order=oid)
            limits[state]=limits[o.shipment]
    caps={r:tuple(v[t%14] for t in range(H)) for r,v in BASE.post_nominal_caps.items()}
    i=replace(BASE,orders=orders,activities=acts,finished_states=finished,state_caps=limits,
              states=frozenset(limits),post_days=tuple(range(H)),settings=dict(BASE.settings,eval_H=H),
              post_nominal_caps=caps,scenarios=risks(caps),experiment_id=f'U{T}',
              experiment_sha256=fingerprint([BASE.experiment_sha256,'U',T]))
    if T==14:
        assert i.scenarios==BASE.scenarios
    assert len(orders)==1286*(T//14)
    assert len({v for o in orders.values() for v in o.members})==sum(o.quantity for o in orders.values())==2000*T
    validate_instance(i)
    return i


def backward(i):
    demand=defaultdict(Counter)
    supply=defaultdict(Counter)
    for l in i.opening_lots+i.history:
        supply[l.state][l.day]+=l.quantity
    for o in i.orders.values():
        demand[o.shipment][o.due]+=o.quantity
    producer={}
    graph=TopologicalSorter()
    for a in i.activities.values():
        ((s,q),)=a.outputs
        assert q==1 and s not in producer
        producer[s]=a
        for part,_ in a.inputs:
            graph.add(part,s)
        graph.add(s)
    starts=Counter()
    for s in graph.static_order():
        a=producer[s]
        stock=0
        for day in sorted(demand[s].keys() | supply[s].keys()):
            stock+=supply[s][day]-demand[s][day]
            if stock>=0: continue
            n=-stock
            stock=0
            t=day-a.lead
            if a.lead in (20,23):
                t-= (t-6)%7
            starts[t,a.id]+=n
            for state,q in a.inputs:
                demand[state][t]+=q*n
    return starts


def balance(i,starts):
    loads=Counter()
    boundary=Counter()
    history=list(i.history)
    for (t,k),n in sorted(starts.items()):
        a=i.activities[k]
        for r,q in a.uses:
            loads[t,r]+=q*n
        if t<0:
            ((s,_),)=a.outputs
            if t+a.lead>=0:
                history.append(Lot(f'SYN:{t}:{k}',s,n,t+a.lead,'history'))
            else:
                boundary[s]+=n
            for x,q in a.inputs:
                boundary[x]-=n*q
    assert all(n>=0 for n in boundary.values())
    opening=i.opening_lots+tuple(Lot('SYN:'+str(s),s,n,0,'opening') for s,n in boundary.items() if n)
    caps={r:tuple(max(n,loads[t,r]) for t,n in enumerate(v)) for r,v in i.post_nominal_caps.items()}
    plans=tuple(replace(p,quantity=max(p.quantity,sum(starts[p.day,k] for k in p.activities))) for p in i.plan)
    return replace(i,opening_lots=opening,history=tuple(history),post_nominal_caps=caps,
                   plan=plans,scenarios=risks(caps),experiment_id='BAL'+i.experiment_id[1:],
                   experiment_sha256=fingerprint([i.experiment_sha256,'BAL',sorted(starts.items())])),loads


def run(T):
    u=expand(T)
    starts=backward(u)
    b,loads=balance(u,starts)
    validate_instance(b)
    delivery={(o.due,o.id):o.quantity for o in b.orders.values()}
    post={k:q for k,q in starts.items() if k[0]>=0}
    changes=[[r,t,u.post_nominal_caps[r][t],q] for r,v in b.post_nominal_caps.items()
             for t,q in enumerate(v) if q!=u.post_nominal_caps[r][t]]
    plans=[[p.source,p.quantity,z.quantity] for p,z in zip(u.plan,b.plan) if p.quantity!=z.quantity]
    negative=[[t,r,q,u.post_nominal_caps[r][t%14]] for (t,r),q in sorted(loads.items()) if t<0]
    obj=dict(T=T,H=T+23,execution_authorized=False,parent=BASE.input_sha256,
             membership_hash=fingerprint([[o.id,o.members,o.due] for o in u.orders.values()]),
             U=u.experiment_sha256,BAL=b.experiment_sha256,capacity_delta=changes,plan_delta=plans,
             dedicated_normal_negative_day_load=negative,
             synthetic_boundary=[vars(l) for l in b.opening_lots+b.history if l.id.startswith('SYN:')],
             rhs={i.experiment_id:{w:s.rhs_sha256 for w,s in i.scenarios.items()} for i in (u,b)},
             normal_starts=[[t,k,n] for (t,k),n in sorted(starts.items()) if not b.activities[k].order_id],
             assembly_and_delivery='exact group demand at due day',status='PENDING')
    path=OUT/f'overlay_{T}.json'
    path.write_text(json.dumps(obj,indent=1))
    pre=replay(b,'PRE',{}, {})
    result=replay(b,'POST',post,delivery,scenario='NR',protection=pre.terminal)
    assert (result.on_time,result.backlog_vehicle_days,result.terminal_unfilled,pre.prep_cost)==(2000*T,0,0,0)
    obj.update(status='WITNESS_PASS',OTD=result.on_time,BD=0,unfilled=0,PRE=0)
    path.write_text(json.dumps(obj,indent=1)+'\n')
    return dict(days=T,orders=result.on_time,groups=len(b.orders),BD=0,unfilled=0,PRE=0,
                cap_changes=len(changes),plan_changes=len(plans),added_lots=len(obj['synthetic_boundary']),
                negative_resource_days=len(negative),sha256=hashlib.sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    with (OUT/'results.csv').open('w',newline='') as f:
        for T in (14,28,42,56):
            row=run(T)
            print(row,flush=True)
            if T==14:
                w=csv.DictWriter(f,fieldnames=row)
                w.writeheader()
            w.writerow(row)


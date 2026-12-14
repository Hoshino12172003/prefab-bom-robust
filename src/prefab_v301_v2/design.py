from dataclasses import replace
from fractions import Fraction as F

import csv,json
from prefab_v301.adapter import Lot, Scenario, fingerprint
from prefab_v301_casea.evidence import prepare
from .model import inputs, ROOT, HIST, RES, MASK, PANELS, periodic, replay, semantic_hash

OUT=ROOT/'docs/v301_phase6b0'
ZERO=(0,)*4
REF=F(3009,40)
RATES=(0,5,10,20,30,50)


def quota(percent):
    return (30030*percent//100,)*2+(3003*percent//1400,)*2


def pathways(b):
    candidates={'historical':HIST,'shared_no_slack':ZERO}
    for r in RATES:
        q=quota(r)
        candidates[f'joint_{r}']=q
        for j in range(4):
            candidates[f'only_{j}_{r}']=HIST[:j]+q[j:j+1]+HIST[j+1:]
    rows=[]
    for name,limits in candidates.items():
        a,c,m,t=limits
        n=min(a//20,c//20,m,t)
        budget=n*F(59,40)
        i=inputs(b,limits=limits,budget=budget).inst
        x=prepare(i,n)
        p=replay(i,'PRE',x,{})
        assert p.prep_cost==budget and p.terminal.get(('zp7','BEV'),0)==n
        # No POST starts: check combined inventory with all future receipts.
        from collections import Counter
        from prefab_v301.verification import _check_stock
        stock=Counter(p.terminal)
        for lot in i.opening_lots+i.history:
            stock[lot.state]+=lot.quantity
        _check_stock(i,stock)
        rows.append([name,*limits,n,str(budget),str(budget/2),
                     str(20*n),str(20*n),n,n,semantic_hash(sorted(x.items()))])
    with (OUT/'resources.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['case','buy','inbound','make','ship','packs','relative_100','relative_50',
                    'buy_used','inbound_used','made','sent','path_hash'])
        w.writerows(rows)


def fixture(b,policy,budget,limits,events):
    # Synthetic two-car technical fixture. Keep one complete four-part BTO recipe.
    o=next(o for o in b.orders.values() if ('zp7','BEV') in dict(o.required_inputs))
    o=replace(o,quantity=2,members=('TEST_A','TEST_B'),due=1)
    base=inputs(b,policy,budget=budget,limits=limits)
    i=base.inst
    acts={k:a for k,a in i.activities.items() if 'battery' in k or k==o.assembly}
    states=frozenset(s for a in acts.values() for s,_ in a.inputs+a.outputs)
    opening=[Lot('TEST:'+s[1],s,1 if s[1]=='BEV' else 2*q,0,'opening') for s,q in o.required_inputs]
    opening.append(Lot('T1',('battery-supplier_inv','BEV'),1,0,'opening'))
    caps={r:(2,)*4 for r in (*RES,'zp7->zp8')}
    scenarios={}
    for w in events:
        v=dict(caps)
        v[RES[-1]]=({'NR':2,'MILD':1,'STOP':0}[w],)*2+(2,2)
        scenarios[w]=Scenario(w,fingerprint(v),() if w=='NR' else (w,),v)
    f=replace(i,experiment_id='SYNTHETIC_TECH_ONLY',settings={'W':23,'eval_H':4,'fixture':True},
              experiment_sha256=semantic_hash([policy,budget,limits,events]),orders={o.id:o},
              states=states,activities=acts,finished_states={o.shipment:i.finished_states[o.shipment]},
              state_caps={s:i.state_caps[s] for s in states},opening_lots=tuple(opening),history=(),
              post_days=tuple(range(4)),resource_units={r:i.resource_units[r] for r in caps},
              pre_caps={r:i.pre_caps[r] for r in RES},post_nominal_caps=caps,scenarios=scenarios,plan=(),plan_mode='NONE',
              holding={s:h for s,h in i.holding.items() if s in states})
    return replace(base,inst=f,procurement=frozenset([RES[0]]))


def cases(b):
    all_events=('NR','STOP')
    loss=(1,2,F(0))
    perfect=(2,0,F(0))
    paid=(2,0,F(59,40))
    for label,mask,B,limits,events,target in [
        ('normal','Unrestricted',3,HIST,('NR',),perfect),
        ('absorbed','Unrestricted',3,HIST,('NR','MILD'),perfect),
        ('zero','Unrestricted',0,HIST,all_events,loss),
        ('scarce','Unrestricted',3,ZERO,all_events,loss),
        ('raw','Raw-only',3,HIST,all_events,loss),
        ('module','Intermediate-only',3,HIST,all_events,loss),
        ('finished','Finished-only',3,HIST,all_events,paid),
        ('open','Unrestricted',3,HIST,all_events,paid),
        ('strict','Strict Mixed',3,HIST,all_events,(2,0,F(59,40)+1+F(1,3650))),
        ('strict_zero','Strict Mixed',0,HIST,all_events,None)]:
        yield label,fixture(b,mask,F(B),limits,events),target


if __name__=='__main__':
    u,b,cycle,starts,delivery,loads=periodic.build()
    pathways(b)
    with (OUT/'daily.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['day','resource','normal_cap','normal_used','shared_residual','extra_hist_cap','reference_used'])
        for t in b.pre_days:
            for r,day,n in zip(RES,(-22,-22,-2,-1),(1020,1020,51,51)):
                cap=b.post_nominal_caps[r][t%14]
                used=loads[t%14,r]
                assert cap>=used
                if r in RES[:2]:
                    assert cap==used
                w.writerow([t,r,cap,used,cap-used,b.pre_caps[r][t+23],n if t==day else 0])
    assert len(periodic.verify(b,starts,delivery))==8775
    items=[]
    for label,data,target in cases(b):
        items.append(dict(id=label,input=data.identity(),target=list(map(str,target)) if target else 'INFEASIBLE',
                          stages=3 if target else 1,fixed=list(data.inst.scenarios) if target else []))
    print(sum(x['stages']+len(x['fixed']) for x in items))
    (OUT/'technical.json').write_text(json.dumps(dict(execution_authorized=False,items=items,
        max_calls=45,params=dict(Threads=1,TimeLimit=30,Seed=0,MIPGap=0,MIPGapAbs=0,
        IntFeasTol=1e-9,FeasibilityTol=1e-8,MemLimit=2,SoftMemLimit=1)),indent=2)+'\n',newline='\n')

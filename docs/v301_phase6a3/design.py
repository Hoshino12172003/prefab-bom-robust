"""Offline design counts and calendar cuts. No solver environment."""
from collections import Counter
import csv
from pathlib import Path
from prefab_v301.adapter import load_candidate, compile_instance

out = Path(__file__).parent
c = load_candidate("A")
i = compile_instance(c,"BASE","unrestricted")
assert not c.data['execution_authorized']
raw=c.data['raw_source']
lead={(u,v):l for _,u,v,l,_ in raw['arcs']['rows']}
assert len(lead)==11
def save(name,rows):
    with (out/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

paths=[]
assert lead['zp7','zp8']==0
for branch in ['engine','gear','battery','seat']:
    root=branch+'-supplier'
    nodes=[root+'_prod',root+'_inv','zp7']
    if branch in ('seat','battery'):
        nodes.insert(0,root+'_trans')
    legs=list(zip(nodes,nodes[1:]))
    suffix=sum(lead[e] for e in legs)
    for u,v in legs:
        r=u+'->'+v
        cap=i.post_nominal_caps[r]
        t=next(t for t,n in enumerate(cap) if n)
        paths.append(dict(branch=branch,arc=r,lead=lead[u,v],remaining=suffix,
                          first_slot=t,earliest_if_inputs_ready=t+suffix,
                          on_time_windows='|'.join(str(h) for h in [14,28,42,56] if t+suffix<h)))
        suffix-=lead[u,v]
assert len(paths)==10
save('paths.csv',paths)

sizes=[]
A=list(i.activities.values())
pre=sum(len(i.start_days(a.id,'PRE')) for a in A)
for m in range(1,5):
    T=14*m
    H=T+23
    g=len(i.orders)*m
    post=sum(H-a.lead for a in A if a.kind!='assembly')+g*H
    n=2+pre+7*(post+2*g*H)+(24+7*H)*(len(i.states)-len(i.orders)+g)
    if m==1:
        assert n==1437568
    ratio=n/1437568
    sizes.append(dict(T=T,H=H,VIN=28000*m,groups=g,integer=n,
                      estimated_rows=round(ratio*806543),estimated_nnz=round(ratio*4889234),
                      build_GiB=round(ratio*1163.89/1024,2),reserve_2x_GiB=round(2*ratio*1163.89/1024,2)))
save('scale.csv',sizes)

demand=Counter()
for o in i.orders.values():
    demand[o.due]+=o.quantity*dict(o.required_inputs).get(('zp7','BEV'),0)
assert sum(demand.values())==3003
# Necessary cut at each day. Only complete historical kits and posted loads.
def envelope(s):
    cell=pack=sent=arr=0
    prod='battery-supplier_prod'
    inv='battery-supplier_inv'
    kits=Counter()
    for lot in i.opening_lots+i.history:
        if lot.state==(prod,'componment_battery1'):
            kits[lot.day]+=lot.quantity//10
    daily=[]
    for t in range(14):
        cell+=kits[t]
        arr+=sent
        sent=min(pack+(159 if t==0 else 0),s.post_caps[inv+'->zp7'][t])
        make=min(cell,s.post_caps[prod+'->'+inv][t])
        pack+=make+(159 if t==0 else 0)-sent
        cell-=make
        daily.append(arr+252)
    return daily

base=envelope(i.scenarios['NR'])
assert base[-1]==1451
risks=[]
for w,s in i.scenarios.items():
    if w=='NR':continue
    r,=[k for k,v in s.post_caps.items() if v!=i.post_nominal_caps[k]]
    day=next(t for t,q in enumerate(s.post_caps[r]) if q!=i.post_nominal_caps[r][t])
    delta=[b-x for b,x in zip(base,envelope(s))]
    risks.append(dict(event=w,resource=r,first_loss=day,earliest_conditional=day+dict(S=22,P=2,T=1)[w[0]],
                      first_ceiling_drop=next((t for t,q in enumerate(delta) if q),'NA'),
                      peak_ceiling_drop=max(delta),last_ceiling_drop=delta[-1]))
save('exposure.csv',risks)

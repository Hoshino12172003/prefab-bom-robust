"""Independent sheet reconstruction and candidate preparation benchmarks."""
from collections import Counter, defaultdict
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
import csv
import hashlib
from pyxlsb import open_workbook
from prefab_v301.adapter import load_candidate,compile_instance
from prefab_v301.verification import replay
from .measure import OUT


def save(name,rows):
    with (OUT/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def source(d):
    path=Path('../2020_dataset_OfAutomotiveProductionNetwork.xlsb')
    assert hashlib.sha256(path.read_bytes()).hexdigest()==d['sources_sha256'][path.as_posix()]
    raw={}
    with open_workbook(str(path)) as book:
        for sheet in book.sheets:
            with book.get_sheet(sheet) as ws:
                lines=ws.rows()
                header=[x.v for x in next(lines)]
                raw[sheet]=[[idx]+[c.v for c in row] for idx,row in enumerate(lines,2)]
                assert header==d['raw_source'][sheet]['columns'][1:]
                assert raw[sheet]==d['raw_source'][sheet]['rows']
    return raw


def cohorts(raw,d):
    orders={v:(dest,q,day) for _,dest,v,q,day in raw['demands']}
    assert len(orders)==len(raw['demands'])==28000
    recipes=defaultdict(Counter)
    for _,p,c,q in raw['BOM']:
        if p!=c:
            recipes[p][c]+=int(q)
    seen=set()
    keys=set()
    for g in d['order_group_overlays']['R0']:
        assert g['vehicle_weight']==1 and g['release_day']==0
        assert g['qualification']=='BTO_ZP7_SINGLE_ZP8' and g['plan_attribute']=='COMMON_UPPER_OR_FIXED'
        assert g['destination']=='zp8' and len(g['vin_ids'])==g['demand']
        keys.add((tuple(sorted(g['bom'].items())),g['due_day']))
        for v in g['vin_ids']:
            assert v not in seen and orders[v]==('zp8',1,61+g['due_day']) and recipes[v]==g['bom']
            seen.add(v)
    assert seen==orders.keys() and len(keys)==len(d['order_group_overlays']['R0'])==1286
    demand=Counter()
    for v,(_,_,day) in orders.items():
        demand[int(day)]+=recipes[v]['BEV']
    return demand,recipes['BEV']


def ledger(raw,d):
    demand,bom=cohorts(raw,d)
    u,t,j,o='battery-supplier_trans','battery-supplier_prod','battery-supplier_inv','zp7'
    edges=[(u,t),(t,j),(j,o)]
    lead={(a,b):int(l) for _,a,b,l,_ in raw['arcs']}
    assert [lead[e] for e in edges]==[20,1,1]
    assert {n for _,n,p in raw['nodes_inflow'] if p in bom or p=='BEV'}=={u}
    caps={(a,b,int(day)):int(q) for _,a,b,day,q in raw['capacity_at_arc']}
    arrivals=defaultdict(Counter)
    sources=[]
    for row,n,p,q,_,_,day in raw['initial_inventories']:
        if p=='BEV' or p in bom:
            assert day==60
            arrivals[60][n,p]+=int(q)
            sources.append(dict(sheet='initial_inventories',row=row,node=n,sku=p,start=60,available=60,qty=int(q)))
    for row,a,b,p,day,q in raw['initial_flows']:
        if p=='BEV' or p in bom:
            at=int(day)+lead[a,b]
            assert day<=60<at and (a,b) in edges
            arrivals[at][b,p]+=int(q)
            sources.append(dict(sheet='initial_flows',row=row,node=b,sku=p,start=int(day),available=at,qty=int(q)))
    save('battery_sources.csv',sources)
    rows=[]
    stock=arrivals[60].copy()
    made=sent=due=used=0
    for day in range(61,75):
        inbound=arrivals[day]
        stock.update(inbound)
        completed,received=made,sent
        stock[j,'BEV']+=completed
        stock[o,'BEV']+=received
        supply,process,transport=[caps[a,b,day] for a,b in edges]
        made=min(process,*(stock[t,p]//q for p,q in bom.items()))
        sent=min(transport,stock[j,'BEV'])
        stock[j,'BEV']-=sent
        due+=demand[day]
        served=min(due-used,stock[o,'BEV'])
        used+=served
        stock[o,'BEV']-=served
        ceiling=stock[o,'BEV']+used
        r=dict(day=day,demand=demand[day],cum_due=due,upstream_cap=supply,make_cap=process,
               ship_cap=transport,hist_T1=inbound[j,'BEV'],hist_OEM=inbound[o,'BEV'],
               completed=completed,received=received,make=made,send=sent,end_T1=stock[j,'BEV'],
               relaxed_withdrawal=served,end_OEM=stock[o,'BEV'],ceiling=ceiling,shortfall=max(0,due-ceiling))
        for p,q in sorted(bom.items()):
            stock[t,p]-=q*made
            r.update({p+'_in':inbound[t,p],p+'_used':q*made,p+'_end':stock[t,p]})
        assert min(stock.values())>=0
        rows.append(r)
    assert (due,ceiling,due-ceiling)==(3003,1451,1552)
    with Path('docs/v301_casea_replay/source_bound.csv').open() as f:
        for r,prior in zip(rows,csv.DictReader(f),strict=True):
            assert r['ceiling']==int(prior['cum_oem_supply_ceiling']) and r['day']==int(prior['day'])
    save('battery_daily.csv',rows)


def prepare(i,n):
    schedule=Counter()
    for a in i.activities.values():
        if 'battery' not in a.id: continue
        sku=a.outputs[0][0][1]
        if sku=='BEV':
            schedule[-2 if a.kind=='processing' else -1,a.id]=n
        else:
            schedule[-22,a.id]=n*dict(i.activities['battery-supplier_prod::battery-supplier_inv::BEV'].inputs)['battery-supplier_prod',sku]
    return schedule


def budgets(i):
    ref=51*F(59,40)
    rows=[]
    for rho in map(F,['0','0.05','0.10','0.25','0.50','0.75','1','1.25']):
        cap=rho*ref
        n=min(51,cap//F(59,40))
        plan=prepare(i,n)
        proof=replay(replace(i,budget=cap),'PRE',plan,{})
        assert proof.terminal.get(('zp7','BEV'),0)==n and proof.prep_cost==n*F(59,40)
        rows.append(dict(rho=float(rho),budget_exact=str(cap),budget=float(cap),witness_units=n,
                         purchase=n,components_freight=n/10,processing=n/4,pack_freight=n/8,holding=0,
                         spend=float(proof.prep_cost),pct_demand=100*n/3003,pct_gap=100*n/1552,
                         buy_load=20*n,upstream_load=20*n,make_load=n,send_load=n))
    save('budget.csv',rows)
    plan=prepare(i,51)
    save('reference.csv',[dict(day=t,activity=k,finish=t+i.activities[k].lead,units=q,
        cost=str(q*i.activities[k].pre_cost),resource=i.activities[k].uses[0][0],
        resource_day_limit=i.pre_caps[i.activities[k].uses[0][0]][t-i.pre_days[0]]) for (t,k),q in sorted(plan.items())])


if __name__=='__main__':
    c=load_candidate('A')
    ledger(source(c.data),c.data)
    budgets(compile_instance(c,'BASE','unrestricted'))
    with Path('docs/v301_casea_replay/parameters.csv').open(encoding='utf-8-sig') as f:
        pars=list(csv.DictReader(f))
    assert {p['field'] for p in pars}==set(c.data['unknown_to_override']) and len(pars)==17
    for p in pars:
        assert p['企业值']=='NULL' and any(x['parameter_id']=='A.U.'+p['field'] and x['value'] is None
                                        for x in c.data['parameter_registry'])
    print('12 sheets, 28000 VIN, 1286 groups, 14 periods, 8 preparation witnesses, 17 unresolved fields verified')

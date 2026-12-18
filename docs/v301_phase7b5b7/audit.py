"""Rebuild public order prefixes without redistributing raw records."""
import csv,hashlib,json
from pathlib import Path
from collections import Counter
from fractions import Fraction
from pyxlsb import open_workbook
from prefab_v301.adapter import load_candidate,require
from prefab_v301_casea.model import panel
from prefab_v301.lccg import representatives
from prefab_v301.verification import replay,validate_bto_bindings,zero_order
from prefab_v301.direct_preflight import semantic_hash

OUT=Path(__file__).resolve().parent
SIZES={'Small':0,'Medium':6,'Full':13}
PACK=('zp7','BEV')
T1=('battery-supplier_inv','BEV')


def source():
    d=load_candidate('A').data
    path=Path('../2020_dataset_OfAutomotiveProductionNetwork.xlsb')
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    require(digest==d['sources_sha256'][path.as_posix()],'workbook')
    with open_workbook(str(path)) as book:
        for k,t in d['raw_source'].items():
            with book.get_sheet(k) as sheet:
                rows=sheet.rows()
                require([c.v for c in next(rows)]==t['columns'][1:],k)
                for j,(a,b) in enumerate(zip(rows,t['rows'],strict=True),2):
                    require([j]+[c.v for c in a]==b,k)
    raw={k:v['rows'] for k,v in d['raw_source'].items()}
    require(d['original_order_release']['value'] is None,'release drift')
    due={}
    for _,node,v,q,t in raw['demands']:
        require(v not in due and q==1 and node=='zp8','order')
        due[v]=t-61
    bom={}
    for _,parent,s,q in raw['BOM']:
        if parent!=s:
            bom.setdefault(parent,Counter())[s]+=q
    lead={(a,b):l for _,a,b,l,_ in raw['arcs']}
    opening,history=Counter(),Counter()
    for _,node,sku,q,_,_,day in raw['initial_inventories']:
        require(day==60,'day')
        opening[node,sku]+=q
    for _,a,b,s,t,q in raw['initial_flows']:
        history[t+lead[a,b]-61,(b,s)]+=q
    return digest,due,bom,opening,history


def validate(i,last,raw):
    _,due,bom,opening,history=raw
    validate_bto_bindings(i)
    zero_order(i)
    seen=set()
    for o in i.orders.values():
        require(o.quantity==len(o.members) and o.release==0,'R0')
        recipe={s[1]:q for s,q in o.required_inputs}
        for v in o.members:
            require(v not in seen and due[v]==o.due and recipe==bom[v],'VIN')
            seen.add(v)
    require(seen=={v for v,t in due.items() if t<=last},'coverage')
    a,b=Counter(),Counter()
    for l in i.opening_lots:
        a[l.state]+=l.quantity
    for l in i.history:
        b[l.day,l.state]+=l.quantity
    require(a==opening and b==history,'boundary')
    replay(i,'PRE',{},{})


def demand(i):
    need=Counter()
    for o in i.orders.values():
        for s,q in o.required_inputs:
            need[s]+=q*o.quantity
    return need


def ceilings(i,last,w):
    # Relax all non-battery competition. PRE credit bypasses all POST arcs.
    a=next(a for a in i.activities.values() if a.outputs==((T1,1),))
    require([q for s,q in a.inputs]==[10,6,4] and a.lead==1,'recipe')
    ship=next(x for x in i.activities.values() if x.outputs==((PACK,1),))
    require(ship.lead==1 and ship.inputs==((T1,1),),'shipping')
    for s,q in a.inputs:
        arc,=[x for x in i.activities.values() if x.outputs==((s,1),)]
        buy,=[x for x in i.activities.values() if x.outputs==arc.inputs]
        require(arc.lead==20 and not buy.inputs and buy.pre_cost==Fraction(1,20),'source')
    require(last<20 and not i.post_totals,'horizon')
    caps=i.scenarios[w].post_caps
    stock=Counter()
    for l in i.opening_lots:
        stock[l.state]+=l.quantity
    credit=int(i.budget)
    due=loss=0
    for day in range(last+1):
        for l in i.history:
            if l.day==day:
                stock[l.state]+=l.quantity
        stock[T1]+=made if day else 0
        stock[PACK]+=sent if day else 0
        sent=min(stock[T1],caps[ship.uses[0][0]][day])
        stock[T1]-=sent
        made=min(caps[a.uses[0][0]][day],*(stock[s]//q for s,q in a.inputs))
        for s,q in a.inputs:
            stock[s]-=q*made
        due+=sum(o.quantity*dict(o.required_inputs).get(PACK,0) for o in i.orders.values() if o.due==day)
        loss=max(loss,due-stock[PACK]-credit)
        yield day+61,due,stock[PACK],credit,loss


def main():
    raw=source()
    full=panel('Full').inst
    total=demand(full)
    report={}
    daily=[]
    excluded=[]
    for size,last in SIZES.items():
        data=panel(size)
        i=data.inst
        validate(i,last,raw)
        for attr in ('opening_lots','history','plan','pre_caps','post_nominal_caps','scenarios','post_days','pre_days','budget','node_caps'):
            require(getattr(i,attr)==getattr(full,attr),attr)
        require(all(full.activities[k]==a for k,a in i.activities.items()),'activity')
        need=demand(i)
        for s,q in sorted(total.items()):
            excluded.append([size,*s,need[s],q-need[s]])
        mapping=representatives(i)
        for w,r in mapping.items():
            require(all(x<=y for k,v in i.scenarios[w].post_caps.items()
                        for x,y in zip(i.scenarios[r].post_caps[k],v,strict=True)),'dominance')
            daily.extend([size,w,*row] for row in ceilings(i,last,w))
        report[size]=dict(due_end=61+last,orders=sum(o.quantity for o in i.orders.values()),
            groups=len(i.orders),bev=need[PACK],configs=len({o.product_config for o in i.orders.values()}),
            raw_release=None,rule='R0',identity=data.identity(),mapping=mapping,
            states=len(i.states),activities=len(i.activities),member_hash=semantic_hash(sorted(v for o in i.orders.values() for v in o.members)))
        print(size,report[size]['orders'],len(i.orders),need[PACK],report[size]['configs'],daily[-1])
    (OUT/'subsets.json').write_text(json.dumps(dict(workbook=raw[0],execution_authorized=False,BASE=report),indent=2))
    for name,header,rows in [('daily','panel track day bev_due zero_pack_ceiling pre_credit late_lower',daily),
                             ('competition','panel node sku retained excluded',excluded)]:
        with (OUT/(name+'.csv')).open('w',newline='') as f:
            csv.writer(f).writerows([header.split(),*rows])


if __name__=='__main__':
    main()

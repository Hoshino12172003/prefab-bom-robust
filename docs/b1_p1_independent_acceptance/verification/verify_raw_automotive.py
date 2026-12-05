"""Independent XLSB-to-stored-compilation comparison, no project source adapter."""
from collections import Counter,defaultdict
import hashlib
from io import BytesIO
import json
from pathlib import Path
from pyxlsb import open_workbook

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]


if __name__=='__main__':
    path=ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb';payload=path.read_bytes()
    stored=json.loads((ROOT/'docs/b1_p1_prototype/automotive_source_compilation.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(payload).hexdigest()==stored['source_sha256']
    raw={}
    with open_workbook(BytesIO(payload)) as wb:
        assert len(wb.sheets)==12
        for name in wb.sheets:
            with wb.get_sheet(name) as sh:
                values=[tuple(c.v for c in row) for row in sh.rows(sparse=True)]
                raw[name]=(values[0],values[1:])
    assert {n:len(rows) for n,(header,rows) in raw.items()}==stored['sheet_rows']
    kinds={p:g for p,g,size in raw['products'][1]}
    assert set(stored['nodes'])=={r[0] for r in raw['nodes'][1]}
    assert {(r['id'],r['group'],r['transportation_size_raw']) for r in stored['materials']}=={(p,g,size) for p,g,size in raw['products'][1] if g!='car'}
    relations=Counter((p,c,int(q)) for p,c,q in raw['BOM'][1]);compiled=Counter((r['parent'],r['child'],r['quantity']) for r in stored['source_bom'])
    compiled.update((r['parent'],r['child'],r['quantity']) for r in stored['identity_conventions'])
    assert relations==compiled
    bom=defaultdict(dict)
    for p,c,q in raw['BOM'][1]:
        if p!=c:bom[p][c]=int(q)
    demand={vin:(node,int(due),int(q)) for node,vin,q,due in raw['demands'][1]};seen=[];group_by_id={}
    for group in stored['conditional_order_groups']:
        group_by_id[group['id']]=group
        assert group['demand']==len(group['order_ids']) and group['release'] is None
        for vin in group['order_ids']:
            node,due,q=demand[vin]
            assert (node,due,q)==(group['node'],group['due'],1) and bom[vin]==group['bom'];seen.append(vin)
    assert len(seen)==len(set(seen))==28000 and set(seen)==set(demand)
    caps={(i,j,int(t)):int(c) for i,j,t,c in raw['capacity_at_arc'][1]}
    arcs={(i,j):(int(lead),g) for i,j,lead,g in raw['arcs'][1]}
    for a in stored['arcs']:
        i,j=a['origin'],a['destination'];assert a['lead_days']==arcs[i,j][0]
        assert {(i,j,int(t)):q for t,q in a['capacity'].items()}=={k:v for k,v in caps.items() if k[:2]==(i,j)}
    assert {(r['node'],r['material'],r['quantity'],r['minimum'],r['maximum'],r['period']) for r in stored['normal_inventory']}==set(raw['initial_inventories'][1])
    assert len(stored['history'])==len(raw['initial_flows'][1])==117
    for lot,row in zip(stored['history'],raw['initial_flows'][1]):
        i,j,p,t,q=row
        assert (lot['origin'],lot['destination'],lot['material'],lot['dispatch'],lot['quantity'])==(i,j,p,t,q)
        assert lot['arrival']==int(t)+arcs[i,j][0] and lot['arrival_relative']==lot['arrival']-60
    assert stored['product_plan_rows']==[list(r) for r in raw['max_flow_product_per_arc'][1]]
    assert stored['group_plan_rows']==[list(r) for r in raw['max_flow_group_per_arc'][1]]
    operations=raw['operations'][1];recipe_checks=0
    for a in stored['activities']:
        i,j=a['origin'],a['destination'];lead,output_group=arcs[i,j]
        assert a['lead_days']==lead and len(a['outputs'])==1 and a['outputs'][0]['quantity']==1
        p=a['outputs'][0]['material'];assert a['outputs'][0]['node']==j
        inputs={r['material']:r['quantity'] for r in a['inputs']};assert all(r['node']==i for r in a['inputs'])
        identity=[r for r in operations if (r[0],r[1],r[2],r[6])==(i,output_group,output_group,1)]
        if identity:
            assert inputs=={p:1}
        else:
            recipe=group_by_id[p]['bom'] if output_group=='car' else bom[p]
            op={r[1]:int(r[4]) for r in operations if (r[0],r[2],r[6])==(i,output_group,1)}
            expected={c:q//op[kinds[c]] for c,q in recipe.items() if kinds[c] in op}
            assert all(q%op[kinds[c]]==0 for c,q in recipe.items() if kinds[c] in op)
            assert inputs==expected
        recipe_checks+=1
    lower=defaultdict(set)
    for parent,children in bom.items():
        if kinds[parent]!='car':
            for child in children:lower[child].add(parent)
    depth={};active=set()
    def visit(item):
        if item in active:raise AssertionError('raw structural BOM cycle')
        if item not in depth:
            active.add(item)
            depth[item]=max([0,*(1+visit(child) for child in bom.get(item,{}))])
            active.remove(item)
        return depth[item]
    for item in kinds:visit(item)
    assert max(depth.values())==stored['statistics']['max_BOM_depth']
    assert all(q==1 for parent,child,q in raw['BOM'][1] if parent==child)
    result=dict(status='PASS_INDEPENDENT_RAW_COMPARISON',source_sha256=stored['source_sha256'],sheets=12,
        nodes=len(stored['nodes']),arcs=len(stored['arcs']),nonVIN_materials=len(stored['materials']),VIN_orders=len(seen),
        conditional_groups=len(group_by_id),recipe_checks=recipe_checks,normal_inventory_rows=len(stored['normal_inventory']),
        historical_rows=len(stored['history']),capacity_rows=len(caps),raw_BOM_rows=sum(relations.values()),
        shared_bottom_inputs_feeding_multiple_nonVIN_assemblies=sum(len(p)>1 for p in lower.values()),
        structural_BOM_DAG=True,max_BOM_depth_edges=max(depth.values()),
        BTO_release_missing=True,plan_interpretation_unresolved=True,complete_solvable_automotive_instance=False,
        GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0)
    (OUT/'independent_automotive_raw_comparison.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))

"""Explicit, hashable diagnostic variants; U0 and original sources unchanged."""
from dataclasses import replace,asdict
from fractions import Fraction as F
from prefab_b0_parametric.schema import Profile
from prefab_b0_parametric.direct import build_direct
from prefab_b0_mechanism.case_adapter import network_payload,fix_preparation,identity
from prefab_b0_mechanism.execution.task_model import task_inputs
from .direct import build_direct as diagnostic_direct

DIAG='DIAGNOSTIC_RESOURCE_RELAXATION_ONLY'

def build(case,task,source):
    v=task['variant'];net=case.network;nom=next(p for p in case.profiles if p.name=='NR')
    key=v.get('layer');p=nom
    if v['kind']=='U0':p=next(p for p in case.profiles if p.name==v['risk_id'])
    elif v['kind'] in ('OUTAGE','SEVERITY','DURATION'):
        duration=v.get('duration',len(net.periods));factor=1-F(v.get('severity','1'))
        values=tuple(factor if j<duration else F(1) for j in range(len(net.periods)))
        p=replace(nom,name=task['task_id'],identity='STRUCTURAL_STRESS_TEST_ONLY:'+identity(v),**{key:values})
    elif v['kind']=='RELAX_U0':p=next(p for p in case.profiles if p.name==v['risk_id'])
    original=network_payload(net);addition=v.get('addition',0)
    if addition:
        initial=dict(net.initial)
        for name,b in zip(('componment_battery1','componment_battery2','componment_battery3'),(10,6,4)):
            assert initial.get(('battery-supplier_prod',name),0)==0
            initial['battery-supplier_prod',name]=addition*b
        net=replace(net,initial=initial)
    relax=v.get('relax',[])
    arcs=[]
    for a in net.arcs:
        kind='production' if a.key==('battery-supplier_prod','battery-supplier_inv') else 'transport' if a.key==('battery-supplier_inv','zp7') else None
        arcs.append(replace(a,capacity={t:max(q,case.network.demand_weight) for t,q in a.capacity.items()}) if kind in relax else a)
    net=replace(net,arcs=tuple(arcs))
    pre,costs,_,_,context=task_inputs(case,dict(task,model='P1_FIXED_ALL_PRE',scenario_ids=['NR']))
    if addition:pre=replace(pre,scope=DIAG)
    direct=(diagnostic_direct if addition else build_direct)(net,(p,),pre,costs,'P1')
    fix_preparation(direct,source['preparation_values'])
    context.update(network=network_payload(net),preparation=asdict(pre),profiles=[asdict(p)],fixed_source_sha256=identity(source),network_identity=identity(network_payload(net)),risk_catalog_sha256=identity(asdict(p)))
    if addition:context.update(diagnostic_initial_addition=addition,diagnostic_scope=DIAG)
    import json
    context=json.loads(json.dumps(context,default=str))
    # Whitelist every changed network field. No orders/BOM/leads/bounds changed.
    new=network_payload(net)
    for k in original:
        if k not in ('initial','arcs'):assert new[k]==original[k],k
    for a,b in zip(original['arcs'],new['arcs']):
        assert {k:z for k,z in a.items() if k!='capacity'}=={k:z for k,z in b.items() if k!='capacity'}
        kind='production' if (a['origin'],a['destination'])==('battery-supplier_prod','battery-supplier_inv') else 'transport' if (a['origin'],a['destination'])==('battery-supplier_inv','zp7') else None
        assert b['capacity']==({t:max(q,case.network.demand_weight) for t,q in a['capacity'].items()} if kind in relax else a['capacity'])
    return direct.model,context,dict(original_network_sha256=identity(original),new_network_sha256=identity(new),variant=v,initial_before=original['initial'],initial_after=new['initial'],capacity_before=[a['capacity'] for a in original['arcs']],capacity_after=[a['capacity'] for a in new['arcs']])

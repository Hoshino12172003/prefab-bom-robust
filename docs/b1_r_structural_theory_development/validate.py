"""Positive and deliberate-negative candidate checks; import no solver SDK."""
import copy,csv,hashlib,json,sys
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'));sys.dont_write_bytecode=True
from prefab_b1_p1.schema import validate_instance
def read(n):return json.loads((OUT/n).read_text(encoding='utf-8'))
d=read('parameterized_bom_candidate.json')['instance'];tests=[]
def negative(name,change):
    x=copy.deepcopy(d);change(x)
    try:validate_instance(x)
    except (ValueError,KeyError):tests.append(dict(test=name,passed=True));return
    raise AssertionError('invalid instance accepted: '+name)
negative('MTS_rejected',lambda x:x.update(order_mode='MTS'))
negative('missing_budget',lambda x:x.pop('budget'))
negative('negative_capacity',lambda x:x['nodes'][0].update(capacity=-1))
negative('insufficient_gross_bound',lambda x:x['states'][0].update(bound=0))
negative('free_production',lambda x:x['activities'][1].update(inputs={}))
negative('transport_changes_material',lambda x:next(a for a in x['activities'] if a['kind']=='TRANSPORT')['outputs'].update({'G':1}))
negative('BTO_PRE_assembly',lambda x:next(a for a in x['activities'] if a['kind']=='ASSEMBLY').update(phase='PRE'))
negative('missing_resource_calendar',lambda x:x['resources'][0]['pre'].pop('-2'))
negative('terminal_car',lambda x:next(s for s in x['states'] if s['id'].startswith('CAR')).update(terminal=True))
negative('risk_capacity_increase',lambda x:x['scenarios'][0]['capacity']['ship'].update({'2':3}))
large=read('generalized_bom_candidate.json')['instance'];raw={};integer={}
for r in read('evidence/risk_factorial_catalog.json'):
    x=copy.deepcopy(large);x['scenarios']=[r['scenario']];validate_instance(x)
    cap=r['scenario']['capacity'];h=hashlib.sha256(json.dumps(cap,sort_keys=True).encode()).hexdigest()
    floored={k:{t:int(F(v)) for t,v in a.items()} for k,a in cap.items()};ih=hashlib.sha256(json.dumps(floored,sort_keys=True).encode()).hexdigest()
    raw.setdefault(h,[]).append(r['scenario']['id']);integer.setdefault(ih,[]).append(r['scenario']['id'])
ss=read('evidence/enumeration_summary.json');assert ss['contexts']==1728 and ss['threshold_checks']==4500
g=read('research_readiness_gate.json');assert not g['EXECUTION_AUTHORIZED'] and g['AUTOMOTIVE_PARAMETER_STATUS']=='BLOCK'
assert all(r['source_type'] in ['DERIVED','EXPERIMENTAL_DESIGN'] for r in csv.DictReader((OUT/'parameter_evidence_register.csv').open(encoding='utf-8-sig')))
for r in csv.DictReader((OUT/'sha256_manifest.csv').open(encoding='utf-8-sig')):assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
result=dict(negative_schema_tests=tests,all_passed=True,risk_profiles=72,raw_RHS_classes=len(raw),integer_resource_classes=len(integer),integer_aliases=[v for v in integer.values() if len(v)>1],parameter_and_manifest_checks=True,new_Gurobi_initializations=0,new_optimize_calls=0,ML_fits=0)
(OUT/'evidence/validation_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k!='integer_aliases'},ensure_ascii=False))

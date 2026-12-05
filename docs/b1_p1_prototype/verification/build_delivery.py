"""Build B1-P1 static review artifacts. No optimization library is imported."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from prefab_b1_p1.synthetic import catalog,build_case,reference_witness
from prefab_b1_p1.replay import replay,operational_accounting
from prefab_b1_p1.execution import code_identity,scaled

OUT=ROOT/'docs/b1_p1_prototype'


def write(name,text):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text.strip()+'\n',encoding='utf-8')


def js(name,value):write(name,json.dumps(value,ensure_ascii=False,indent=2))


def table(name,rows,fields=None):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def build():
    cases=catalog();tasks=[];statistics=[];references=[];witness_audits=[]
    for case in cases:
        d=case['instance'];e=case['expected'];m=build_case(case);name=d['id']
        if e['feasible']:
            flows,deliveries=reference_witness(case);v=replay(m,flows,deliveries)
            assert not m.audit(v),(name,m.audit(v))
            assert (v['eta'],m.context['cost'].value(v))==(e['service'],e['cost'])
            allowed=[s['id'] for s in d['states'] if s['terminal']]
            if 'optimal_policies' in e:
                coords=e['policy_coordinates']
                policies=[{s:dict(zip(coords,p)).get(s,0) for s in allowed} for p in e['optimal_policies']]
            else:
                policies=[{s:v['X|'+s] for s in allowed}]
            e['terminal_policies']=policies
            e['terminal_ranges']={s:[min(p[s] for p in policies),max(p[s] for p in policies)] for s in allowed}
            e['range_justification']='Independent endpoint enumeration for T1; fixed terminal constraints for T3; otherwise positive incremental cost, source bounds and hand resource/demand proof in derivation. Timing schedules are not claimed unique.'
            budget=2+2*len(allowed)+math.prod(hi-lo+1 for lo,hi in e['terminal_ranges'].values())
            js(f'witnesses/{name}.json',dict(status='HAND_SCHEDULE_EXACT_MATRIX_CHECK_NOT_SOLVER_CERTIFICATION',
                assignment=v,exact_service=v['eta'],exact_cost=str(m.context['cost'].value(v)),matrix_residual='ALL_ORIGINAL_RATIONAL_ROWS_SATISFIED',
                exposure_item_days={s:str(expr.value(v)) for s,expr in m.context['exposure'].items()},
                new_terminal_pipeline_batches_by_activity={w:{a:str(expr.value(v)) for a,expr in values['new_by_activity'].items()}
                                                          for w,values in m.context['pipelines'].items()},
                historical_terminal_lot_ids={w:values['historical'] for w,values in m.context['pipelines'].items()}))
            js(f'witnesses/{name}_operational_accounting.json',operational_accounting(m,v))
        else:
            e.update(terminal_policies=None,terminal_ranges=None);budget=1
        params=dict(Threads=1,Seed=0,TimeLimit=30,SoftMemLimit=1,MemLimit=2,MIPGap=0,MIPGapAbs=0,
                    FeasibilityTol=1e-9,IntFeasTol=1e-9,OptimalityTol=1e-9)
        protocol=dict(protocol_version='B1-P1-SYNTHETIC-VALIDATION-0.1',scope='SYNTHETIC_VERIFICATION_ONLY',
            execution_authorized=False,required_solver_version=[13,0,1],gurobi_parameters=params,
            max_calls_per_instance=budget,joint_policy_set_required=True,expected=e,
            time_limit_scope='PER_OPTIMIZE_NOT_TOTAL_TASK',memory_limit_scope='GUROBI_ENVIRONMENT_NOT_PYTHON_PROCESS_GUARANTEE',
            stop_on_any_uncertified_or_mismatch=True,no_automatic_retry=True)
        case_file=f'synthetic_instances/{name}.json';protocol_file=f'protocols/{name}.json'
        js(case_file,case);js(protocol_file,protocol)
        tasks.append(dict(id=name,case_file=case_file,protocol_file=protocol_file,model_sha256=m.fingerprint(),
                          feasible_expected=e['feasible'],max_optimize_calls=budget,scope='SYNTHETIC_VERIFICATION_ONLY'))
        statistics.append(dict(instance_id=name,scenarios=len(d['scenarios']),states=len(d['states']),
                               activities=len(d['activities']),**m.statistics(),model_sha256=m.fingerprint()))
        references.append(dict(instance_id=name,feasible=e['feasible'],expected_service=e['service'],expected_cost=e['cost'],
                               terminal_policies=json.dumps(e['terminal_policies'],sort_keys=True),
                               terminal_ranges=json.dumps(e['terminal_ranges'],sort_keys=True),
                               independent_basis=e['reference_method'],derivation=e['derivation'],scope=d['scope'],call_budget=budget))
    table('small_instance_static_size.csv',statistics);table('hand_calculated_reference_results.csv',references)
    inputs=[dict(path=p.relative_to(OUT).as_posix(),sha256=sha(p))
            for folder in ('synthetic_instances','protocols') for p in sorted((OUT/folder).glob('*.json'))]
    js('validation_task_manifest.json',dict(version='B1-P1-0.1',code_sha256=code_identity(),tasks=tasks,
        total_call_budget=sum(t['max_optimize_calls'] for t in tasks),input_sha256=inputs,
        Gurobi_initializations_this_stage=0,optimize_calls_this_stage=0,formal_automotive_optimization_authorized=False))
    js('execution_authorization.json',dict(execution_authorized=False,authorized_by=None,authorized_at=None,
        scope='NO_SOLVER_EXECUTION_AUTHORIZED_IN_B1_P1_DEVELOPMENT',code_sha256=code_identity(),
        model_sha256_allowlist=[],protocol_sha256=None,requires_separate_human_review=True))
    # Verify frozen ancestor manifests against the pre-development snapshot.
    before={r['path']:r['sha256'] for r in csv.DictReader((OUT/'history_before_sha256.csv').open(encoding='utf-8-sig'))}
    identity_checks=[]
    for relative in ('docs/b1_architecture_refinement/protected_input_sha256.csv','docs/b1_architecture_refinement/sha256_manifest.csv',
                     'docs/b1_automotive_network_architecture/sha256_manifest.csv'):
        manifest=ROOT/relative;bad=[];count=0
        for r in csv.DictReader(manifest.open(encoding='utf-8-sig')):
            p=Path(r['path']);p=p if p.is_absolute() else ROOT/p
            count+=1
            if before.get(str(p))!=r['sha256']:bad.append(str(p))
        identity_checks.append(dict(manifest=relative,checked=count,mismatches=bad))
    js('baseline_identity_checks.json',identity_checks)
    if any(r['mismatches'] for r in identity_checks):raise ValueError('ancestor identity mismatch')
    # Static U0 replay identity only, never promoted to the B1 candidate risk set.
    grid=ROOT/'artifacts/v25_phase22_20261110_222857/formal_managerial_scenario_grid.csv'
    rows=list(csv.DictReader(grid.open(encoding='utf-8-sig')))
    differences=[]
    for r in rows:
        rho=json.loads(r['factor_paths'])[0]
        for x in range(4):
            for t,value in enumerate(rho,1):
                from fractions import Fraction as F
                kit=int(F(value)*x)
                material=[int(F(value)*b*x) for b in (10,6,4)]
                exact=[b*kit for b in (10,6,4)]
                if material!=exact:differences.append(dict(scenario=r['scenario_id'],kits=x,period=t,rho=value,
                                                          B0_released=exact,B1_independent_material_release=material))
    js('b0_release_mapping_audit.json',dict(source=str(grid),source_sha256=sha(grid),frozen_U0_trajectories=len(rows),
        tested_kit_values=[0,1,2,3],independent_material_vs_kit_floor_differences=len(differences),
        examples=differences[:12],status='FULL_STATE_EQUIVALENCE_NOT_ESTABLISHED',B1_default_risk_catalog_inherits_U0=False))
    print(json.dumps(dict(cases=len(cases),call_budget=sum(t['max_optimize_calls'] for t in tasks),
                         max_variables=max(s['integer_variables'] for s in statistics),
                         baseline_checks=identity_checks),ensure_ascii=False))


if __name__=='__main__':build()

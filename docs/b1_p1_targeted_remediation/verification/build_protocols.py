"""Versioned Gate1 bindings and separate8-query Q specification. Never authorize."""
import csv
from fractions import Fraction as F
import hashlib
from itertools import product
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1];P1=ROOT/'docs/b1_p1_prototype'
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
from prefab_b1_p1.synthetic import build_case
from prefab_b1_p1.execution import code_identity,scaled
from prefab_b1_p1.ledger import equality_key,file_hash
from prefab_b1_p1.exact_q import first_stage_policy,build_exact_q
from prefab_b1_p1.linear import Expr


def js(name,value):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')


def table(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


if __name__=='__main__':
    source=json.loads((P1/'validation_task_manifest.json').read_text(encoding='utf-8'))
    selected=[r for r in csv.DictReader((ROOT/'docs/b1_p1_independent_acceptance/staged_solver_call_manifest.csv').open(encoding='utf-8-sig')) if r['planned_gate']=='GATE_1']
    task_ids=list(dict.fromkeys(r['instance_id'] for r in selected));assert len(selected)==44 and len(task_ids)==12
    models={};cases={};parity=[]
    for t in source['tasks']:
        c=json.loads((P1/t['case_file']).read_text(encoding='utf-8'));m=build_case(c)
        assert m.fingerprint()==t['model_sha256'],t['id']
        models[t['id']]=m;cases[t['id']]=c
        parity.append(dict(instance_id=t['id'],old_model_sha256=t['model_sha256'],new_model_sha256=m.fingerprint(),
                           matrix_and_objective_unchanged=True,expectation_file_sha256=file_hash(P1/t['case_file'])))
    table('frozen_35_model_parity.csv',parity)
    calls=[];csv_rows=[]
    for index,row in enumerate(selected,1):
        m=models[row['instance_id']];e=cases[row['instance_id']]['expected'];kind=row['objective_layer']
        fixed=[];candidate=None;sense=row['direction']
        if kind=='PRIMARY_SERVICE':sense='max';expr=m.objectives[0][1]
        else:
            fixed=[(m.objectives[0][1],e['service'])]
            if kind=='SECONDARY_PREP_COST':sense='min';expr=m.objectives[1][1]
            else:
                fixed.append((m.objectives[1][1],e['cost']))
                if kind=='TERMINAL_RANGE':expr=m.context['terminal'][row['coordinate']]
                else:
                    sense='min';expr=Expr();candidate=json.loads(row['candidate_policy'])
                    fixed.extend((m.context['terminal'][s],qty) for s,qty in candidate.items())
        spec=dict(id=f'G1-{index:03d}',original_call_id=row['call_id'],task_id=row['instance_id'],kind=kind,
            sense=sense,objective=scaled(expr),fixed_equalities=sorted(equality_key(ex,v) for ex,v in fixed),
            candidate_policy=candidate,expected_status=row['expected_status'],
            expected_value=None if row['expected_exact_objective']=='NULL' else str(F(row['expected_exact_objective'])),
            model_sha256=m.fingerprint())
        calls.append(spec)
        csv_rows.append(dict(gate1_call_id=spec['id'],original_call_id=row['call_id'],task_id=spec['task_id'],
            target_layer=kind,sense=sense,objective_identity=hashlib.sha256(json.dumps(spec['objective'],sort_keys=True).encode()).hexdigest(),
            expected_status=spec['expected_status'],expected_value=spec['expected_value'],
            candidate_policy=json.dumps(candidate,sort_keys=True),model_sha256=m.fingerprint(),stage='GATE_1',execution_authorized=False))
    table('gate1_execution_manifest.csv',csv_rows)
    tasks=[]
    for name in task_ids:
        t=next(r for r in source['tasks'] if r['id']==name)
        tasks.append(dict(id=name,case_file='docs/b1_p1_prototype/'+t['case_file'],
            instance_protocol_file='docs/b1_p1_prototype/'+t['protocol_file'],
            instance_protocol_sha256=file_hash(P1/t['protocol_file']),model_sha256=t['model_sha256'],
            call_ids=[r['id'] for r in calls if r['task_id']==name],
            expected_outcome='LEXICOGRAPHIC_OPTIMAL_CERTIFIED' if cases[name]['expected']['feasible'] else 'ROBUST_INFEASIBLE'))
    inputs=[dict(path='docs/b1_p1_prototype/'+r['path'],sha256=r['sha256']) for r in source['input_sha256']]
    for path in ['docs/b1_p1_prototype/validation_task_manifest.json','docs/b1_p1_prototype/sha256_manifest.csv',
                 'docs/b1_p1_independent_acceptance/staged_solver_call_manifest.csv',
                 'docs/b1_p1_independent_acceptance/finite_reference_audit.json',
                 'docs/b1_architecture_refinement/02_refined_complete_model.md']:
        inputs.append(dict(path=path,sha256=file_hash(ROOT/path)))
    protocol=dict(protocol_version='B1-P1-R1-GATE1-1',stage='GATE_1',code_sha256=code_identity(),max_optimize_calls=44,
                  tasks=tasks,calls=calls,inputs=inputs,automatic_gate2=False,allow_retry=False,
                  resume_scope='CERTIFIED_TASK_BOUNDARY_ONLY; uncertain reservation remains charged and blocked',
                  required_solver_version=[13,0,1],resource_parameters_unchanged=True)
    js('gate1_protocol.json',protocol)
    js('gate1_authorization.json',dict(execution_authorized=False,stage='GATE_1',protocol_sha256=file_hash(OUT/'gate1_protocol.json'),
        code_sha256=code_identity(),task_ids=task_ids,max_optimize_calls=44,grant_id=None,authorized_by=None,authorized_at=None,
        run_id='B1-P1-R1-GATE1-001',run_directory=str(ROOT/'experiments/b1_p1/gate1_runs/B1-P1-R1-GATE1-001')))
    # Keep the old CLI's dry-run contract; old case/protocol bytes are referenced, not rewritten.
    compat_tasks=[dict(t,case_file='../../b1_p1_prototype/'+t['case_file'],protocol_file='../../b1_p1_prototype/'+t['protocol_file'])
                  for t in source['tasks'] if t['id'] in task_ids]
    compat=dict(source,code_sha256=code_identity(),tasks=compat_tasks,total_call_budget=44,
                input_sha256=[dict(path='../../b1_p1_prototype/'+r['path'],sha256=r['sha256']) for r in source['input_sha256']])
    js('gate1/validation_task_manifest.json',compat)
    js('gate1/execution_authorization.json',json.loads((OUT/'gate1_authorization.json').read_text(encoding='utf-8')))
    supplement=[]
    for t in source['tasks']:
        if not t['id'].startswith('T3_'):continue
        case=cases[t['id']];model=models[t['id']]
        witness=P1/'witnesses'/(t['id']+'.json');values=json.loads(witness.read_text(encoding='utf-8'))['assignment']
        assert not model.audit(values)
        decisions={n:values[n] for n,v in model.variables.items() if v['stage']=='PRE'}
        policy=first_stage_policy(model,decisions,dict(type='FROZEN_HAND_VERIFIED_PRE_TRACE_NOT_SOLVER_LABEL',
            path=witness.relative_to(ROOT).as_posix(),sha256=file_hash(witness)))
        policy_path='supplemental/policies/'+t['id']+'.json';js(policy_path,policy)
        for i,omega in enumerate(case['instance']['scenarios']):
            q=build_exact_q(case['instance'],policy,omega['id']);qid=f'T3Q-{len(supplement)+1:03d}'
            js('supplemental/specifications/'+qid+'.json',q.to_dict())
            supplement.append(dict(query_id=qid,instance_id=t['id'],policy_id=policy['policy_id'],
                policy_file=policy_path,policy_sha256=file_hash(OUT/policy_path),fixed_PRE_variables=len(decisions),
                scenario_id=omega['id'],objective='max independent single-scenario service with all PRE q/J/X fixed',
                model_sha256=q.fingerprint(),expected_Q=case['expected']['scenario_Q'][i],expected_status='OPTIMAL',
                max_optimize_calls=1,reuse_certified_result=False,
                independent_reference='B1-R T3.01-T3.03; independent_acceptance/finite_reference_audit.json',
                certification='OPTIMAL+gap0+original rational rows+full PRE fixed+objective bound+policy/scenario identity',
                actual_execution_authorized=False,part_of_Gate1=False))
    assert len(supplement)==8
    table('t3_exact_q_supplemental_manifest.csv',supplement)
    js('t3_exact_q_supplemental_protocol.json',dict(protocol_version='B1-P1-R1-T3Q-1',stage='T3_EXACT_Q_SUPPLEMENT',
        code_sha256=code_identity(),max_optimize_calls=8,queries=supplement,execution_authorized=False,
        live_entry_not_enabled=True,Gate1_budget_unchanged=44,original213_protocol_unchanged=True,
        reuse_certified_results=0,independent_hand_labels_are_expected_values_not_solver_certificates=True,
        gurobi_parameters=json.loads((P1/'protocols/T3_flip_left.json').read_text(encoding='utf-8'))['gurobi_parameters']))
    print(json.dumps(dict(code_sha256=code_identity(),unchanged_models=35,Gate1_instances=12,Gate1_calls=44,T3_separate_calls=8,
                          execution_authorized=False,real_solver_calls=0),indent=2))

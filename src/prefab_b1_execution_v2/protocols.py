"""Derive approved tasks from immutable original manifests, never new instances."""
import csv
from fractions import Fraction as F
import json
from pathlib import Path
from prefab_b1_p1.synthetic import build_case
from prefab_b1_p1.exact_q import build_exact_q
from prefab_b1_p1.linear import Expr
from .execution import code_identity,scaled
from .ledger import equality_key,file_hash,GateStopped

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'docs/b1_p1_execution_extension'
P1=ROOT/'docs/b1_p1_prototype'
R1=ROOT/'docs/b1_p1_targeted_remediation'


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def rows(path):
    with Path(path).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))


def model_for(task,root=ROOT):
    case=read(root/task['case_file'])
    if task['stage']=='GATE2':return build_case(case)
    if task['stage']=='T3':return build_exact_q(case['instance'],read(root/task['policy_file']),task['scenario_id'])
    raise GateStopped('unsupported stage')


def derive(stage):
    original=read(P1/'validation_task_manifest.json')
    done=rows(ROOT/'docs/b1_p1_gate1_validation/gate1_actual_call_ledger.csv')
    completed={r['original_call_id'] for r in done}
    source=rows(ROOT/'docs/b1_p1_independent_acceptance/staged_solver_call_manifest.csv')
    assert len(source)==213 and len(completed)==44
    selected=[r for r in source if r['call_id'] not in completed]
    assert len(selected)==169 and len({r['instance_id'] for r in selected})==23
    assert all(r['planned_gate']=='GATE_2_CORE' for r in selected)
    tasks=[];calls=[]
    if stage=='GATE2':
        for name in dict.fromkeys(r['instance_id'] for r in selected):
            old=next(t for t in original['tasks'] if t['id']==name)
            task=dict(stage=stage,id=name,case_file='docs/b1_p1_prototype/'+old['case_file'],
                instance_protocol_file='docs/b1_p1_prototype/'+old['protocol_file'],
                instance_protocol_sha256=file_hash(P1/old['protocol_file']),model_sha256=old['model_sha256'],
                expected_outcome='LEXICOGRAPHIC_OPTIMAL_CERTIFIED',call_ids=[])
            model=model_for(task);assert model.fingerprint()==old['model_sha256']
            expected=read(ROOT/task['case_file'])['expected']
            for r in (x for x in selected if x['instance_id']==name):
                kind=r['objective_layer'];fixed=[];candidate=None;sense=r['direction']
                if kind=='PRIMARY_SERVICE':sense='max';expr=model.objectives[0][1]
                else:
                    fixed=[(model.objectives[0][1],expected['service'])]
                    if kind=='SECONDARY_PREP_COST':sense='min';expr=model.objectives[1][1]
                    else:
                        fixed.append((model.objectives[1][1],expected['cost']))
                        if kind=='TERMINAL_RANGE':expr=model.context['terminal'][r['coordinate']]
                        else:
                            sense='min';expr=Expr();candidate=json.loads(r['candidate_policy'])
                            fixed.extend((model.context['terminal'][s],v) for s,v in candidate.items())
                cid='G2-'+r['call_id'];task['call_ids'].append(cid)
                calls.append(dict(id=cid,original_call_id=r['call_id'],task_id=name,kind=kind,sense=sense,
                    objective=scaled(expr),fixed_equalities=sorted(equality_key(e,v) for e,v in fixed),
                    candidate_policy=candidate,expected_status=r['expected_status'],
                    expected_value=None if r['expected_exact_objective']=='NULL' else str(F(r['expected_exact_objective'])),
                    model_sha256=model.fingerprint()))
            tasks.append(task)
    elif stage=='T3':
        for q in read(R1/'t3_exact_q_supplemental_protocol.json')['queries']:
            config=OUT/'configs'/(q['query_id']+'.json')
            task=dict(stage=stage,id=q['query_id'],case_file=f"docs/b1_p1_prototype/synthetic_instances/{q['instance_id']}.json",
                policy_file='docs/b1_p1_targeted_remediation/'+q['policy_file'],policy_id=q['policy_id'],
                scenario_id=q['scenario_id'],expected_Q=q['expected_Q'],
                instance_protocol_file=config.relative_to(ROOT).as_posix(),instance_protocol_sha256=file_hash(config),
                model_sha256=q['model_sha256'],expected_outcome='EXACT_Q_CERTIFIED',call_ids=[q['query_id']])
            m=model_for(task);assert m.fingerprint()==q['model_sha256']
            calls.append(dict(id=q['query_id'],original_call_id=q['query_id'],task_id=q['query_id'],kind='EXACT_Q',
                sense='max',objective=scaled(m.objectives[0][1]),fixed_equalities=[],candidate_policy=None,
                expected_status='OPTIMAL',expected_value=str(q['expected_Q']),model_sha256=m.fingerprint()))
            tasks.append(task)
    else:raise GateStopped('only GATE2 and T3; Gate1 cannot be reexecuted')
    files=[P1/'validation_task_manifest.json',ROOT/'docs/b1_p1_independent_acceptance/staged_solver_call_manifest.csv',
        ROOT/'docs/b1_p1_gate1_validation/sha256_manifest.csv',R1/'remediation_sha256_manifest.csv',
        R1/'t3_exact_q_supplemental_protocol.json']
    files.extend(ROOT/r['path'] for r in rows(ROOT/'docs/b1_p1_gate1_validation/sha256_manifest.csv'))
    files.extend(P1/r['path'] for r in original['input_sha256'])
    if stage=='T3':
        files.extend(ROOT/t['policy_file'] for t in tasks)
        files.extend(ROOT/t['instance_protocol_file'] for t in tasks)
    return dict(protocol_version='B1-EXECUTION-V2-1',stage=stage,code_sha256=code_identity(),
        max_optimize_calls=169 if stage=='GATE2' else 8,tasks=tasks,calls=calls,
        inputs=[dict(path=p.relative_to(ROOT).as_posix(),sha256=file_hash(p)) for p in sorted(set(files))],
        automatic_next_stage=False,allow_retry=False,resume_scope='CERTIFIED_TASK_BOUNDARY_ONLY')


def verify(path):
    p=read(path)
    if p!=derive(p['stage']):raise GateStopped('protocol does not equal immutable source-derived task specification')
    return p


def freeze():
    OUT.mkdir(exist_ok=True);(OUT/'configs').mkdir(exist_ok=True)
    qprotocol=read(R1/'t3_exact_q_supplemental_protocol.json')
    for q in qprotocol['queries']:
        config=dict(required_solver_version=[13,0,1],gurobi_parameters=qprotocol['gurobi_parameters'],max_calls_per_instance=1,expected_Q=q['expected_Q'])
        (OUT/'configs'/(q['query_id']+'.json')).write_text(json.dumps(config,indent=2),encoding='utf-8')
    for stage in ('GATE2','T3'):
        p=derive(stage);path=OUT/(stage.lower()+'_protocol.json');path.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
        auth=dict(execution_authorized=False,stage=stage,protocol_sha256=file_hash(path),code_sha256=code_identity(),
            max_optimize_calls=p['max_optimize_calls'],task_ids=[t['id'] for t in p['tasks']],grant_id=None,
            run_id='B1-EXEC-V2-'+stage+'-001',run_directory=str(ROOT/'experiments/b1_p1/execution_v2'/stage),authorized_by=None,authorized_at=None)
        (OUT/(stage.lower()+'_authorization.json')).write_text(json.dumps(auth,ensure_ascii=False,indent=2),encoding='utf-8')

"""Delegate to the unchanged frozen runner; independently audit each task before continuing.

No alternative solve logic, no changed model or parameter, no automatic recovery.
"""
import csv
from datetime import datetime,timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
R1=ROOT/'docs/b1_p1_targeted_remediation';PROTOCOL=R1/'gate1_protocol.json'
AUTH=OUT/'gate1_authorization_record.json'
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
from prefab_b1_p1.execution import execute_authorized,code_identity
from prefab_b1_p1.gate1 import run_gate1,verify_protocol
from prefab_b1_p1.replay import replay


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def now():return datetime.now(timezone.utc).isoformat()


def residuals(model,raw):
    values={k:F(str(v)) for k,v in raw.items()}
    rounded={k:round(v) for k,v in values.items()}
    assert not model.audit(rounded)
    violation=F(0);material=F(0);bound=F(0);integer=F(0)
    for name,e,sense in model.rows:
        value=e.value(values);res=abs(value) if sense=='=' else max(F(0),value)
        violation=max(violation,res)
        if name.startswith(('pre_balance|','post_balance|','terminal|')):material=max(material,res)
    for k,s in model.variables.items():
        bound=max(bound,-values[k],values[k]-F(s['ub']))
        integer=max(integer,abs(values[k]-rounded[k]))
    flows={};deliveries={}
    for key,value in rounded.items():
        bits=key.split('|')
        if bits[0]=='q':flows[bits[1],bits[2],bits[3],int(bits[4])]=value
        elif bits[0]=='y':deliveries[bits[1],bits[2],int(bits[3])]=value
    recovered=replay(model,flows,deliveries,eta=rounded['eta'])
    differences={k:str(F(recovered[k])-v) for k,v in rounded.items() if F(recovered[k])!=v}
    assert not differences,differences
    assert integer<=F(1,10**9) and bound<=F(1,10**9)
    return dict(max_original_row_violation=str(violation),max_material_balance_residual=str(material),
        max_bound_violation=str(bound),max_integer_residual=str(integer),exact_rounded_row_violations=0,
        independent_event_replay='PASS',independent_replay_mismatches=0)


if __name__=='__main__':
    # This file does not grant authorization. The independently issued record is required.
    review=read(OUT/'targeted_review_gate.json');history=read(OUT/'historical_sha_review.json')
    assert review['all_conditions_passed'] and history['passed'] and read(AUTH)['execution_authorized'] is True
    assert code_identity()==review['code_sha256'] and sha(PROTOCOL)==review['protocol_sha256']
    for r in csv.DictReader((R1/'remediation_sha256_manifest.csv').open(encoding='utf-8-sig')):
        assert sha(ROOT/r['path'])==r['sha256'],r['path']
    protocol=verify_protocol(ROOT,PROTOCOL);run=Path(read(AUTH)['run_directory'])
    assert not run.exists(),'Never restart or reset an existing run automatically'
    save('authorization_issued.json',read(AUTH))
    issued_sha=sha(AUTH);start=time.perf_counter();entered=[];task_audits=[];call_audits=[]
    outcome=dict(status='RUNNING',started_at=now(),authorization_issued_sha256=issued_sha,
                 executor='unchanged prefab_b1_p1.gate1.run_gate1 -> execution.execute_authorized')
    save('execution_observation.json',outcome)

    def audited_delegate(model,authorization_path,output_path,instance_protocol_path,controller,task_id):
        entered.append(task_id);print('START '+task_id,flush=True)
        result=execute_authorized(model,authorization_path,output_path,instance_protocol_path,controller=controller,task_id=task_id)
        config=read(instance_protocol_path);expected=config['expected']
        reference=next(r['computed'] for r in read(OUT/'independent35_recheck.json')['instances'] if r['instance_id']==task_id)
        assert expected['feasible']==reference['feasible']
        actual_calls=[c for c in protocol['calls'] if c['task_id']==task_id]
        for c in actual_calls:
            artifact=run/'calls'/(c['id']+'.json');data=read(artifact);raw=data['raw_result']
            assert data['accepted'] and raw['status']==c['expected_status']
            if raw['status']=='OPTIMAL':physical=residuals(model,raw['values'])
            else:
                assert raw['status']=='INFEASIBLE' and not expected['feasible'] and raw.get('solution_count',0)==0
                physical=dict(max_original_row_violation=None,max_material_balance_residual=None,
                    max_bound_violation=None,max_integer_residual=None,exact_rounded_row_violations=None,
                    independent_event_replay='NOT_APPLICABLE_NO_FEASIBLE_SOLUTION',independent_replay_mismatches=None)
            call_audits.append(dict(call_id=c['id'],task_id=task_id,raw_artifact_sha256=sha(artifact),**physical))
        if expected['feasible']:
            assert F(result['service'])==F(expected['service'])==F(reference['service'])
            assert F(result['cost'])==F(expected['cost'])==F(reference['cost'])
            policy=result['policy_analysis']
            assert policy['cohort_ranges']==expected['terminal_ranges']==reference['terminal_ranges']
            canonical=lambda ps:{json.dumps(p,sort_keys=True) for p in ps}
            assert canonical(policy['joint_terminal_policies'])==canonical(expected['terminal_policies'])==canonical(reference['terminal_policies'])
            assert all(x['value_source']=='ROBUST_SOLUTION_ACHIEVED_SERVICE_NOT_EXACT_Q' for x in result['scenario_services'].values())
            assert not any(k=='Q_exact' for k in result)
        else:
            assert result['status']=='ROBUST_INFEASIBLE' and result['service'] is None and result['cost'] is None
        task_audits.append(dict(instance_id=task_id,status=result['status'],independent_answer_match=True,
            physical_replay='PASS' if expected['feasible'] else 'NOT_APPLICABLE_EXPECTED_INFEASIBLE',
            actual_calls=len(actual_calls),model_sha256=model.fingerprint(),instance_protocol_sha256=sha(instance_protocol_path)))
        save('independent_runtime_audit.json',dict(tasks=task_audits,calls=call_audits,all_audited_tasks_pass=True))
        save('execution_observation.json',dict(outcome,task_entries=entered,independently_audited_tasks=len(task_audits),
            certified_calls_audited=len(call_audits),wall_seconds=time.perf_counter()-start))
        print('AUDITED '+task_id+' calls='+str(len(actual_calls)),flush=True)
        return result

    try:
        status=run_gate1(ROOT,PROTOCOL,AUTH,run,executor=audited_delegate)
        outcome.update(status='GATE_COMPLETE' if status['gate_complete'] else 'INCOMPLETE',controller_status=status)
    except BaseException as exc:
        outcome.update(status='BLOCK_DURING_EXECUTION',error=repr(exc),traceback=traceback.format_exc())
        print(outcome['traceback'],flush=True)
    finally:
        outcome.update(finished_at=now(),task_entries=entered,wall_seconds=time.perf_counter()-start)
        # Keep issued bytes as evidence; revoke the live record after completion/failure.
        auth=read(AUTH);auth.update(execution_authorized=False,closed_at=now(),closure_reason=outcome['status'],
            authorization_issued_sha256=issued_sha)
        AUTH.write_text(json.dumps(auth,ensure_ascii=False,indent=2),encoding='utf-8')
        save('authorization_closure.json',dict(execution_authorized=False,issued_sha256=issued_sha,
            closed_record_sha256=sha(AUTH),closure_reason=outcome['status'],closed_at=auth['closed_at']))
        outcome['execution_authorized']=False;save('execution_observation.json',outcome)
    print(json.dumps(outcome,ensure_ascii=False,indent=2),flush=True)
    raise SystemExit(0 if outcome['status']=='GATE_COMPLETE' else 1)

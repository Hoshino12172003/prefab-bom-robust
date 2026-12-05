"""Explicit one-stage launch through the versioned controller; close grant on exit."""
import csv
from datetime import datetime,timezone
from fractions import Fraction as F
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
from prefab_b1_execution_v2.protocols import verify,model_for
from prefab_b1_execution_v2.execution import execute_authorized,code_identity
from prefab_b1_execution_v2.cli import run


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m


if __name__=='__main__':
    stage=sys.argv[1];assert stage in ('GATE2','T3')
    reviewer=read(OUT/'reviewer_gate.json')
    assert reviewer['passed'] is True and reviewer['code_sha256']==code_identity()
    assert reviewer['launcher_sha256']==sha(Path(__file__))
    assert read(OUT/'verification/regression_summary.json')['passed']
    assert read(OUT/'historical_integrity_review.json')['passed']
    for r in read(OUT/'protected_snapshot.json'):assert sha(ROOT/r['path'])==r['sha256']
    if stage=='T3':
        assert read(OUT/'gate2_independent_result_gate.json')['passed'] is True
    protocol_path=OUT/(stage.lower()+'_protocol.json');p=verify(protocol_path)
    auth=read(OUT/(stage.lower()+'_authorization.json'));assert auth['execution_authorized'] is False
    folder=OUT/'results'/stage;folder.mkdir(parents=True,exist_ok=False)
    auth.update(execution_authorized=True,grant_id='USER-20261205-'+stage,authorized_by='USER_CONDITIONAL_AUTHORIZATION_AFTER_INDEPENDENT_ACCEPTANCE',
        authorized_at=datetime.now(timezone.utc).isoformat(),independent_review_sha256=sha(OUT/'reviewer_gate.json'))
    live=folder/'authorization.json'
    protocol_sha=sha(protocol_path);start=time.perf_counter();task_audits=[];call_audits=[];state=None
    old_observer=load('read_only_physical_checks',ROOT/'docs/b1_p1_gate1_validation/verification/execute_and_observe.py')
    old_mps=load('read_only_MPS_checks',ROOT/'docs/b1_p1_gate1_validation/verification/audit_results.py')
    run_root=Path(auth['run_directory']);assert not run_root.exists()
    def observe(model,authorization,output,config_path,controller,task_id):
        print('START '+stage+' '+task_id,flush=True)
        result=execute_authorized(model,authorization,output,config_path,controller=controller,task_id=task_id)
        task=next(t for t in p['tasks'] if t['id']==task_id)
        expected=read(ROOT/task['case_file'])['expected']
        calls=[c for c in p['calls'] if c['task_id']==task_id]
        for i,c in enumerate(calls,1):
            record=read(run_root/'calls'/(c['id']+'.json'));raw=record['raw_result']
            assert record['accepted'] and raw['status']==c['expected_status']
            if raw['status']=='OPTIMAL':physical=old_observer.residuals(model,raw['values'])
            else:
                assert c['kind']=='JOINT_MEMBERSHIP' and c['candidate_policy'] not in expected['terminal_policies']
                physical=dict(max_original_row_violation=None,max_material_balance_residual=None,independent_event_replay='EXPECTED_INFEASIBLE_MEMBERSHIP_EXCLUSION')
            audit_call=dict(c)
            if stage=='T3':audit_call['kind']='PRIMARY_SERVICE'
            nv,nc,added=old_mps.check_mps(Path(output)/f'call_{i:03d}.mps',model,audit_call,expected)
            call_audits.append(dict(call_id=c['id'],task_id=task_id,kind=c['kind'],status=raw['status'],objective=raw['objective'],bound=raw['bound'],gap=raw['gap'],runtime=raw['runtime'],
                integer_variables=nv,constraints=nc,model_sha256=model.fingerprint(),config_sha256=sha(config_path),**physical))
        if stage=='GATE2':
            assert result['service']==str(expected['service']) and F(result['cost'])==F(expected['cost'])
            assert result['policy_analysis']['cohort_ranges']==expected['terminal_ranges']
            assert {json.dumps(x,sort_keys=True) for x in result['policy_analysis']['joint_terminal_policies']}=={json.dumps(x,sort_keys=True) for x in expected['terminal_policies']}
            assert all(s['value_source']=='ROBUST_SOLUTION_ACHIEVED_SERVICE_NOT_EXACT_Q' for s in result['scenario_services'].values())
        else:
            assert result['status']=='EXACT_Q_CERTIFIED' and F(result['Q_exact'])==F(task['expected_Q'])
            assert result['policy_id']==task['policy_id'] and result['scenario_id']==task['scenario_id']
        task_audits.append(dict(id=task_id,status=result['status'],answer_match=True,physical_and_MPS_match=True))
        save(folder/'observed_checks.json',dict(tasks=task_audits,calls=call_audits))
        print('AUDITED '+task_id,flush=True);return result
    try:
        save(live,auth);save(folder/'authorization_issued.json',auth)
        state=run(stage,live,run_root,executor=observe)
        outcome=dict(status='COMPLETE' if state['gate_complete'] else 'INCOMPLETE',controller=state)
    except BaseException as exc:
        outcome=dict(status='BLOCK_DURING_EXECUTION',error=repr(exc),traceback=traceback.format_exc());print(outcome['traceback'],flush=True)
    finally:
        auth.update(execution_authorized=False,closed_at=datetime.now(timezone.utc).isoformat())
        save(live,auth)
    outcome.update(stage=stage,wall_seconds=time.perf_counter()-start,execution_authorized=False,protocol_sha256=protocol_sha,
        observed_tasks=len(task_audits),observed_calls=len(call_audits),ML_FITS=0)
    save(folder/'execution_outcome.json',outcome)
    print(json.dumps(outcome,indent=2),flush=True)
    raise SystemExit(0 if outcome['status']=='COMPLETE' else 1)

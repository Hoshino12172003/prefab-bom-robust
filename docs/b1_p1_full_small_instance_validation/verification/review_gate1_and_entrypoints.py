"""Read-only Gate 1 acceptance and frozen next-stage entry-point inspection.

Never initializes or imports Gurobi. Never executes historical report mains.
"""
from collections import Counter
import csv
from fractions import Fraction as F
import hashlib
import importlib.abc
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
G1=ROOT/'docs/b1_p1_gate1_validation';R1=ROOT/'docs/b1_p1_targeted_remediation';P1=ROOT/'docs/b1_p1_prototype'
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
attempts=[]


class BlockSDK(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='gurobipy' or fullname.startswith('gurobipy.'):
            attempts.append(fullname);raise AssertionError('No solver permitted during independent result acceptance')


def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(n,v):(OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def table(n,data):
    with (OUT/n).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def load(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def history():
    source=rows(P1/'history_before_sha256.csv');assert len(source)==len({r['path'] for r in source})==20884
    start=time.perf_counter();bad=[]
    for i,r in enumerate(source,1):
        p=Path(r['path'])
        if not p.is_file() or sha(p)!=r['sha256']:bad.append(r['path'])
        if i%2000==0:print(f'history {i}/20884 mismatches={len(bad)}',flush=True)
    save('historical_integrity_review.json',dict(files=20884,mismatches=bad,passed=not bad,elapsed_seconds=time.perf_counter()-start))
    assert not bad,bad
    print('historical20884 PASS',flush=True)


def results():
    from prefab_b1_p1.execution import code_identity,scaled
    from prefab_b1_p1.synthetic import build_case
    from prefab_b1_p1.ledger import _journal,_fold,verify_result_archive,Gate1Controller,GateStopped
    from prefab_b1_p1.gate1 import verify_protocol
    from prefab_b1_p1.replay import replay
    for manifest in [G1/'sha256_manifest.csv',R1/'remediation_sha256_manifest.csv']:
        source=rows(manifest);assert len(source)==len({r['path'] for r in source})
        assert all(sha(ROOT/r['path'])==r['sha256'] for r in source),manifest
    original=rows(P1/'sha256_manifest.csv');assert len(original)==193
    mapping={r['path']:r for r in rows(R1/'source_change_mapping.csv')}
    for r in original:
        p=ROOT/r['path'] if r['path'] not in mapping else ROOT/mapping[r['path']]['original_archive']
        assert sha(p)==r['sha256']
    for r in read(R1/'preserved_inputs.json'):assert sha(ROOT/r['path'])==r['sha256']
    assert sha(P1/'sha256_manifest.csv')==sha(R1/'original_delivery_manifest.csv')
    xml=list(ET.parse(G1/'verification/review_pytest.xml').getroot().iter('testcase'))
    assert len(xml)==len({r.get('classname')+'::'+r.get('name') for r in xml})==178
    assert not [r for r in xml if any(r.find(s) is not None for s in ['failure','error','skipped'])]
    classes=Counter('B1' if '.test_b1_p1.' in r.get('classname','') else 'B0' if r.get('classname','').endswith('test_b0_parametric') else 'R1' for r in xml)
    assert classes==dict(B1=86,B0=54,R1=38),classes
    text=(G1/'verification/review_test_results.txt').read_text(encoding='utf-8')
    assert re.search(r'Ran 30 tests in [^\n]+\n\s*OK\s*$',text)
    assert read(G1/'static_review.json')['tests_passed']==208
    manifest=read(P1/'validation_task_manifest.json');models={};references={}
    finite=load('independent_event_enumerator_readonly',ROOT/'docs/b1_p1_independent_acceptance/verification/finite_reference_audit.py')
    prior={r['instance_id']:r['computed'] for r in read(G1/'independent35_recheck.json')['instances']}
    for t in manifest['tasks']:
        c=read(P1/t['case_file']);m=build_case(c);assert m.fingerprint()==t['model_sha256']
        models[t['id']]=m;references[t['id']]=finite.evaluate(c['instance'])
        assert references[t['id']]==prior[t['id']]
    p=verify_protocol(ROOT,R1/'gate1_protocol.json');issued=read(G1/'authorization_issued.json');run=Path(issued['run_directory'])
    assert read(G1/'gate1_authorization_record.json')['execution_authorized'] is False
    assert read(G1/'authorization_closure.json')['issued_sha256']==sha(G1/'authorization_issued.json')
    assert read(G1/'authorization_closure.json')['closed_record_sha256']==sha(G1/'gate1_authorization_record.json')
    journal=_journal(run/'ledger.jsonl');state=_fold(journal,p,run)
    assert state['done'] and len(state['charged'])==len(state['accepted'])==44 and len(state['completed'])==12
    assert state['active_call'] is None and not state['stopped']
    assert journal[0]['payload']['authorization_sha256']==sha(G1/'authorization_issued.json')
    mps_audit=load('previous_MPS_reader_readonly',G1/'verification/audit_results.py')
    ledger_csv={r['call_id']:r for r in rows(G1/'gate1_actual_call_ledger.csv')}
    accepted=[];task_audits=[];statuses=Counter();log_calls=0
    for task in p['tasks']:
        tid=task['id'];model=models[tid];ref=references[tid];folder=run/'tasks'/tid
        verify_result_archive(folder,len(task['call_ids']));result=read(folder/'result.json')
        expected=read(ROOT/task['case_file'])['expected'];calls=[c for c in p['calls'] if c['task_id']==tid]
        log=(folder/'solver.log').read_text(encoding='utf-8');count=len(re.findall('^Optimize a model with ',log,re.MULTILINE))
        assert count==len(calls);log_calls+=count
        for index,call in enumerate(calls,1):
            raw_file=run/'calls'/(call['id']+'.json');data=read(raw_file);r=data['raw_result'];statuses[r['status']]+=1
            assert data['accepted'] and r['status']==call['expected_status']
            assert ledger_csv[call['id']]['original_call_id']==call['original_call_id']
            assert ledger_csv[call['id']]['raw_result_sha256']==sha(raw_file)
            mps_audit.check_mps(folder/f'call_{index:03d}.mps',model,call,expected)
            maximum=None
            if r['status']=='OPTIMAL':
                assert r['gap']==0 and set(r['values'])==set(model.variables)
                values={n:F(str(v)) for n,v in r['values'].items()};rounded={n:round(v) for n,v in values.items()}
                assert all(abs(v-rounded[n])<=F(1,10**9) for n,v in values.items())
                assert not model.audit(rounded)
                raw=call['objective'];value=F(raw['constant'])+sum(F(coef)*rounded[n] for n,coef in raw['terms'].items())
                assert value/F(raw['scale'])==F(call['expected_value'])
                assert all(abs(F(str(r[k]))-value)<=F(1,10**7) for k in ('objective','bound'))
                material=[abs(e.value(values)) for n,e,s in model.rows if n.startswith(('pre_balance|','post_balance|','terminal|'))]
                maximum=max(material,default=F(0));assert maximum==0
                flows={};delivered={}
                for n,v in rounded.items():
                    bits=n.split('|')
                    if bits[0]=='q':flows[bits[1],bits[2],bits[3],int(bits[4])]=v
                    if bits[0]=='y':delivered[bits[1],bits[2],int(bits[3])]=v
                assert replay(model,flows,delivered,eta=rounded['eta'])==rounded
            else:assert not expected['feasible'] and r['solution_count']==0 and not r['values']
            accepted.append(dict(call_id=call['id'],original_call_id=call['original_call_id'],instance_id=tid,status=r['status'],
                model_sha256=model.fingerprint(),MPS_and_layer_locks_match=True,independent_target_match=True,
                material_residual=None if maximum is None else str(maximum),replay_pass=maximum is not None))
        assert result['status']==task['expected_outcome']
        if ref['feasible']:
            assert F(result['service'])==F(ref['service']) and F(result['cost'])==F(ref['cost'])
            a=result['policy_analysis'];assert a['cohort_ranges']==ref['terminal_ranges']
            assert {json.dumps(x,sort_keys=True) for x in a['joint_terminal_policies']}=={json.dumps(x,sort_keys=True) for x in ref['terminal_policies']}
            assert all(s['value_source']=='ROBUST_SOLUTION_ACHIEVED_SERVICE_NOT_EXACT_Q' for s in result['scenario_services'].values())
        else:assert result['service'] is None and result['cost'] is None
        task_audits.append(dict(instance_id=tid,result_status=result['status'],independent_answer_match=True,call_count=len(calls)))
    assert statuses==dict(OPTIMAL=42,INFEASIBLE=2) and log_calls==44
    frozen=rows(ROOT/'docs/b1_p1_independent_acceptance/staged_solver_call_manifest.csv')
    completed={r['original_call_id'] for r in accepted};assert len(frozen)==len({r['call_id'] for r in frozen})==213
    remaining=[r for r in frozen if r['call_id'] not in completed]
    assert len(remaining)==169 and len({r['instance_id'] for r in remaining})==23
    assert all(r['planned_gate']=='GATE_2_CORE' for r in remaining)
    assert {r['call_id'] for r in frozen if r['planned_gate']=='GATE_1'}==completed
    table('gate2_execution_manifest.csv',[dict(r,execution_state='NOT_EXECUTED',execution_authorized=False) for r in remaining])
    # Prove rejection using a TEMP derived descriptor and a never-existing authorization.
    # No authorized snapshot is created, no live entry is called, no frozen input is changed.
    with tempfile.TemporaryDirectory(prefix='b1_stage_scope_review_') as tmp:
        temp=Path(tmp);descriptor=dict(stage='GATE_2',max_optimize_calls=169,
            tasks=[dict(id=x) for x in dict.fromkeys(r['instance_id'] for r in remaining)],
            calls=[dict(id=r['call_id']) for r in remaining])
        candidate=temp/'derived_not_a_frozen_protocol.json';candidate.write_text(json.dumps(descriptor),encoding='utf-8')
        try:Gate1Controller(ROOT,candidate,temp/'never_authorized.json',temp/'never_started')
        except GateStopped as exc:entry_error=str(exc)
        else:raise AssertionError('Unexpected existing Gate 2 support')
        assert not (temp/'never_started').exists()
    assert read(R1/'t3_exact_q_supplemental_protocol.json')['live_entry_not_enabled'] is True
    assert not attempts and 'gurobipy' not in sys.modules
    table('gate1_rechecked_calls.csv',accepted)
    save('gate1_result_recheck.json',dict(passed=True,tests_verified_from_original_XML_and_log=208,tests_rerun_this_stage=0,
        test_nodes_unique=True,test_skips=0,test_failures=0,independent35_recomputed=True,
        original_manifest193_checked=True,remediation_manifest71_checked=True,Gate1_manifest254_checked=True,
        tasks=task_audits,call_status_counts=dict(statuses),calls=44,logs_optimize_blocks=44,
        exact_Q_claims=False,information_structure_scope='shared PRE; scenario POST; terminal membership fixed; full PRE Q excluded',
        original213_calls=213,remaining_original_calls=169,remaining_instances=23,Gate1_authorization_closed=True,
        code_sha256=code_identity(),protocol_sha256=sha(R1/'gate1_protocol.json'),
        GUROBI_INITIALIZATIONS_ADDED=0,OPTIMIZE_CALLS_ADDED=0,ML_FITS=0))
    save('execution_entrypoint_blocker.json',dict(blocker='FROZEN_EXECUTION_CONTROL_SUPPORTS_GATE1_ONLY',
        severity='EXECUTION_BLOCKER',Gate2_calls_derived_from_original_manifest=169,Gate2_instances=23,
        existing_controller_rejection=entry_error,T3_live_entry_not_enabled=True,
        prohibited_workarounds=['change frozen source','subclass or monkey-patch gate restrictions',
            'use a raw SDK session bypassing the authorization ledger','rename Gate2 as Gate1','reissue exhausted Gate1 grant'],
        required_resolution='separate authorization for a versioned execution-control extension and independent zero-solver acceptance',
        core_physical_model_change_required=False,original213_change_required=False,
        new_authorization_issued=False,GUROBI_INITIALIZATIONS_ADDED=0,OPTIMIZE_CALLS_ADDED=0))
    git=lambda *a:subprocess.check_output(['git',*a],cwd=ROOT).decode('utf-8','replace').rstrip('\r\n')
    status=git('-c','core.quotepath=false','status','--porcelain','--untracked-files=all')
    (OUT/'workspace_status.txt').write_text(status+'\n',encoding='utf-8')
    save('baseline_identity.json',dict(branch=git('branch','--show-current'),HEAD=git('rev-parse','HEAD'),
        mathematical_spec='B1R.01-B1R.39',implementation='B1-P1-R1',schema='B1-P1-0.1',code_sha256=code_identity(),
        Gate1_protocol_sha256=sha(R1/'gate1_protocol.json'),original213_sha256=sha(ROOT/'docs/b1_p1_independent_acceptance/staged_solver_call_manifest.csv'),
        supplemental8_sha256=sha(R1/'t3_exact_q_supplemental_protocol.json'),uncommitted_worktree=True))
    print('Gate1 result review PASS; remaining23/169 confirmed; frozen Gate2/T3 live entry BLOCKED',flush=True)


if __name__=='__main__':
    assert 'gurobipy' not in sys.modules;sys.meta_path.insert(0,BlockSDK())
    if sys.argv[1]=='history':history()
    elif sys.argv[1]=='results':results()
    else:raise ValueError('history/results only')

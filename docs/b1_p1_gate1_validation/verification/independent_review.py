"""Gate 1 read-only review. No solver import; outputs only this review directory."""
import contextlib
import csv
import hashlib
import importlib.abc
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
R1=ROOT/'docs/b1_p1_targeted_remediation';P1=ROOT/'docs/b1_p1_prototype'
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
os.environ['PYTHONDONTWRITEBYTECODE']='1'


def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def load(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


class BlockSDK(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='gurobipy' or fullname.startswith('gurobipy.'):
            raise AssertionError('Gurobi forbidden before independent review passes')


def history(output_name='historical_sha_review.json'):
    start=time.perf_counter();items=rows(P1/'history_before_sha256.csv');bad=[]
    assert len(items)==len({r['path'] for r in items})==20884
    for i,r in enumerate(items,1):
        p=Path(r['path'])
        if not p.is_file() or sha(p)!=r['sha256']:bad.append(r['path'])
        if i%2000==0:print(f'historical SHA scan {i}/{len(items)} mismatches={len(bad)}',flush=True)
    save(output_name,dict(files_checked=len(items),mismatches=bad,passed=not bad,
        elapsed_seconds=time.perf_counter()-start,GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0))
    assert not bad,bad
    print('historical SHA full scan PASS',flush=True)


def static():
    from prefab_b1_p1.execution import code_identity,scaled
    from prefab_b1_p1.synthetic import build_case
    from prefab_b1_p1.gate1 import verify_protocol
    from prefab_b1_p1.linear import Expr
    from prefab_b1_p1.ledger import equality_key
    from fractions import Fraction as F
    manifest=rows(R1/'remediation_sha256_manifest.csv')
    assert len(manifest)==len({r['path'] for r in manifest})
    assert all(sha(ROOT/r['path'])==r['sha256'] for r in manifest)
    mappings={r['path']:r for r in rows(R1/'source_change_mapping.csv')}
    originals=rows(P1/'sha256_manifest.csv');assert len(originals)==193
    for r in originals:
        p=ROOT/r['path'] if r['path'] not in mappings else ROOT/mappings[r['path']]['original_archive']
        assert sha(p)==r['sha256'],r['path']
    assert sha(P1/'sha256_manifest.csv')==sha(R1/'original_delivery_manifest.csv')
    for r in read(R1/'preserved_inputs.json'):assert sha(ROOT/r['path'])==r['sha256'],r['path']
    original_manifest=read(P1/'validation_task_manifest.json');models={};parity=[]
    for task in original_manifest['tasks']:
        c=read(P1/task['case_file']);p=read(P1/task['protocol_file']);m=build_case(c)
        assert m.fingerprint()==task['model_sha256'] and p['expected']==c['expected']
        models[task['id']]=m;parity.append(dict(instance_id=task['id'],model_sha256=m.fingerprint(),case_sha256=sha(P1/task['case_file'])))
    frozen=rows(ROOT/'docs/b1_p1_independent_acceptance/staged_solver_call_manifest.csv')
    assert len(frozen)==len({r['call_id'] for r in frozen})==213
    selected=[r for r in frozen if r['planned_gate']=='GATE_1']
    protocol=verify_protocol(ROOT,R1/'gate1_protocol.json')
    assert len(selected)==len(protocol['calls'])==44 and len(protocol['tasks'])==12
    for old,new in zip(selected,protocol['calls']):
        assert old['call_id']==new['original_call_id'] and old['instance_id']==new['task_id']
        m=models[old['instance_id']];p=read(P1/'protocols'/(old['instance_id']+'.json'))
        e=p['expected'];kind=old['objective_layer'];fixed=[];candidate=None
        if kind=='PRIMARY_SERVICE':sense='max';expr=m.objectives[0][1]
        else:
            fixed=[(m.objectives[0][1],e['service'])]
            if kind=='SECONDARY_PREP_COST':sense='min';expr=m.objectives[1][1]
            else:
                fixed.append((m.objectives[1][1],e['cost']))
                if kind=='TERMINAL_RANGE':sense=old['direction'];expr=m.context['terminal'][old['coordinate']]
                else:
                    sense='min';expr=Expr();candidate=json.loads(old['candidate_policy'])
                    fixed.extend((m.context['terminal'][s],v) for s,v in candidate.items())
        assert new['sense']==sense and new['objective']==scaled(expr)
        assert new['fixed_equalities']==sorted(equality_key(ex,v) for ex,v in fixed)
        assert new['candidate_policy']==candidate and new['expected_status']==old['expected_status']
        assert new['expected_value']==(None if old['expected_exact_objective']=='NULL' else str(F(old['expected_exact_objective'])))
    for p in [P1/'execution_authorization.json',R1/'gate1_authorization.json',R1/'gate1/execution_authorization.json']:
        assert read(p)['execution_authorized'] is False
    assert not Path(read(R1/'gate1_authorization.json')['run_directory']).exists()
    text=io.StringIO()
    import pytest
    with contextlib.redirect_stdout(text),contextlib.redirect_stderr(text):
        exit_code=pytest.main([str(ROOT/'tests/test_b1_p1.py'),str(ROOT/'tests/test_b0_parametric.py'),
            str(ROOT/'tests/test_b1_p1_remediation.py'),'-q','-p','no:cacheprovider','--junitxml='+str(OUT/'verification/review_pytest.xml')])
    theory=load('review_b1r_theory',ROOT/'docs/b1_architecture_refinement/verification/verify_refinement.py')
    result=unittest.TextTestRunner(stream=text,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(theory.TheoryTests))
    (OUT/'verification/review_test_results.txt').write_text(text.getvalue(),encoding='utf-8')
    cases=list(ET.parse(OUT/'verification/review_pytest.xml').getroot().iter('testcase'))
    count=lambda name:sum(name in r.get('classname','').split('.') for r in cases)
    assert exit_code==0 and result.wasSuccessful() and result.testsRun==30 and not result.skipped
    assert count('test_b1_p1')==86 and count('test_b0_parametric')==54 and count('test_b1_p1_remediation')==38
    assert len(cases)==len({r.get('classname')+'::'+r.get('name') for r in cases})==178
    assert not [r for r in cases if r.find('skipped') is not None or r.find('failure') is not None or r.find('error') is not None]
    finite=load('review_independent_finite',ROOT/'docs/b1_p1_independent_acceptance/verification/finite_reference_audit.py')
    previous={r['instance_id']:r['computed'] for r in read(ROOT/'docs/b1_p1_independent_acceptance/finite_reference_audit.json')['instances']}
    independent=[]
    for task in original_manifest['tasks']:
        c=read(P1/task['case_file']);computed=finite.evaluate(c['instance'])
        assert computed==previous[task['id']],task['id']
        independent.append(dict(instance_id=task['id'],computed=computed,match=True))
    save('independent35_recheck.json',dict(instances=independent,passed=True))
    status=subprocess.check_output(['git','-c','core.quotepath=false','status','--porcelain','--untracked-files=all'],cwd=ROOT).decode('utf-8','replace')
    (OUT/'workspace_before.txt').write_text(status,encoding='utf-8')
    save('static_review.json',dict(passed=True,tests_passed=208,tests_failed=0,tests_skipped=0,
        original_B1=86,original_B0=54,original_B1R=30,targeted=38,independent_instances=35,model_fingerprints=parity,
        new_manifest_entries=len(manifest),original_manifest_entries=193,original_calls=213,Gate1_calls=44,Gate1_tasks=12,
        code_sha256=code_identity(),protocol_sha256=sha(R1/'gate1_protocol.json'),
        branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT).decode().strip(),
        HEAD=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip(),
        GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0,SDK_loaded='gurobipy' in sys.modules))
    print('static208 + independent35 + frozen identities PASS',flush=True)


if __name__=='__main__':
    assert 'gurobipy' not in sys.modules;sys.meta_path.insert(0,BlockSDK())
    if sys.argv[1]=='history':history()
    elif sys.argv[1]=='history-after':history('historical_sha_after.json')
    elif sys.argv[1]=='static':static()
    else:raise ValueError('history/static only')

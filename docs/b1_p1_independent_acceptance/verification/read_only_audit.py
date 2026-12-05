"""Independent read-only provenance and test replay; writes only this audit folder."""
import builtins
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

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parents[1]
P1=ROOT/'docs/b1_p1_prototype'
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'src'),str(ROOT)]
os.environ['PYTHONDONTWRITEBYTECODE']='1'
blocked=[]


class BlockSDK(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='gurobipy' or fullname.startswith('gurobipy.'):
            blocked.append(fullname);raise RuntimeError('Gurobi import forbidden in independent read-only acceptance')


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def js(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')


def snapshot():
    def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode('utf-8','replace').rstrip('\r\n')
    return dict(branch=git('branch','--show-current'),HEAD=git('rev-parse','HEAD'),
                status_porcelain=git('-c','core.quotepath=false','status','--porcelain','--untracked-files=all'))


def hashes():
    started=time.perf_counter();cache={};checks=[]
    for label,path,absolute in [('delivery',P1/'sha256_manifest.csv',False),('historical',P1/'history_before_sha256.csv',True)]:
        rows=list(csv.DictReader(path.open(encoding='utf-8-sig')));bad=[]
        for r in rows:
            p=Path(r['path']) if absolute else ROOT/r['path']
            key=str(p)
            if key not in cache:cache[key]=digest(p) if p.is_file() else 'MISSING'
            if cache[key]!=r['sha256']:bad.append(dict(path=key,expected=r['sha256'],actual=cache[key]))
        checks.append(dict(scope=label,entries=len(rows),unique_entries=len({r['path'] for r in rows}),mismatches=bad))
    listed={r['path'] for r in csv.DictReader((P1/'sha256_manifest.csv').open(encoding='utf-8-sig'))}
    actual={p.relative_to(ROOT).as_posix() for directory in (P1,ROOT/'src/prefab_b1_p1') for p in directory.rglob('*')
            if p.is_file() and '__pycache__' not in p.parts and p!=P1/'sha256_manifest.csv'}|{'tests/test_b1_p1.py'}
    report=dict(checks=checks,missing_from_delivery_manifest=sorted(actual-listed),listed_but_outside_expected_scope=sorted(listed-actual),
                manifest_sha256=digest(P1/'sha256_manifest.csv'),authorization_sha256=digest(P1/'execution_authorization.json'),
                seconds=round(time.perf_counter()-started,3),GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0)
    report['passed']=all(not r['mismatches'] and r['entries']==r['unique_entries'] for r in checks) and listed==actual
    js('hash_verification.json',report);js('git_before.json',snapshot())
    print(json.dumps(report,ensure_ascii=False,indent=2));return report['passed']


def tests():
    sys.meta_path.insert(0,BlockSDK())
    import pytest
    old=ET.parse(P1/'verification/pytest_results.xml').getroot()
    original_cases=list(old.iter('testcase'))
    # Disable pytest's cache; XML and logs are independent new audit artifacts.
    stdout=io.StringIO()
    with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stdout):
        code=pytest.main([str(ROOT/'tests/test_b1_p1.py'),str(ROOT/'tests/test_b0_parametric.py'),'-q','-p','no:cacheprovider',
                          '--junitxml='+str(OUT/'verification/independent_pytest.xml')])
    module_path=ROOT/'docs/b1_architecture_refinement/verification/verify_refinement.py'
    spec=importlib.util.spec_from_file_location('b1r_independent_readonly_tests',module_path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(module.TheoryTests))
    newcases=list(ET.parse(OUT/'verification/independent_pytest.xml').getroot().iter('testcase'))
    ids=[c.get('classname')+'::'+c.get('name') for c in newcases]
    original_ids=[c.get('classname')+'::'+c.get('name') for c in original_cases]
    report=dict(pytest_exit_code=int(code),B1_tests=sum('test_b1_p1' in c.get('classname','') for c in newcases),
                B0_tests=sum('test_b0_parametric' in c.get('classname','') for c in newcases),B1R_tests=result.testsRun,
                pytest_collected=len(newcases),unique_pytest_node_ids=len(set(ids)),
                pytest_skipped=sum(c.find('skipped') is not None for c in newcases),
                pytest_failures=sum(c.find('failure') is not None or c.find('error') is not None for c in newcases),
                unittest_skipped=len(result.skipped),unittest_failures=len(result.failures),unittest_errors=len(result.errors),
                original_node_ids_match=set(ids)==set(original_ids),finite_check_counts=module.COUNTS,
                blocked_Gurobi_imports=blocked,Gurobi_module_loaded='gurobipy' in sys.modules,
                GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0)
    report['passed']=code==0 and result.wasSuccessful() and not blocked and not report['pytest_skipped'] and len(ids)==len(set(ids))
    js('independent_test_replay.json',report)
    (OUT/'verification/independent_test_output.txt').write_text(stdout.getvalue()+'\nB1-R:\n'+stream.getvalue(),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2));return report['passed']


if __name__=='__main__':
    if sys.argv[1]=='hashes':ok=hashes()
    elif sys.argv[1]=='tests':ok=tests()
    else:raise ValueError('unknown read-only audit mode')
    raise SystemExit(not ok)

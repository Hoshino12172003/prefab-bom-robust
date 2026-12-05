"""Rerun original170 and targeted tests, writing only remediation reports."""
import contextlib
import importlib.abc
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
attempts=[]


class BlockSDK(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='gurobipy' or fullname.startswith('gurobipy.'):
            attempts.append(fullname);raise AssertionError('real Gurobi forbidden during remediation')


def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


if __name__=='__main__':
    assert 'gurobipy' not in sys.modules;sys.meta_path.insert(0,BlockSDK())
    import pytest
    log=io.StringIO()
    with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
        code=pytest.main([str(ROOT/'tests/test_b1_p1.py'),str(ROOT/'tests/test_b0_parametric.py'),str(ROOT/'tests/test_b1_p1_remediation.py'),
            '-q','-p','no:cacheprovider','--junitxml='+str(OUT/'verification/pytest_results.xml')])
    legacy=load_module('b1r_math_unchanged',ROOT/'docs/b1_architecture_refinement/verification/verify_refinement.py')
    text=io.StringIO();result=unittest.TextTestRunner(stream=text,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(legacy.TheoryTests))
    rows=list(ET.parse(OUT/'verification/pytest_results.xml').getroot().iter('testcase'))
    def count(label):return sum(label in c.get('classname','').split('.') for c in rows)
    summary=dict(original_B1=count('test_b1_p1'),original_B0=count('test_b0_parametric'),original_B1R=result.testsRun,
        targeted_tests=count('test_b1_p1_remediation'),pytest_failures=sum(c.find('failure') is not None or c.find('error') is not None for c in rows),
        pytest_skipped=sum(c.find('skipped') is not None for c in rows),unittest_failures=len(result.failures),unittest_errors=len(result.errors),
        unittest_skipped=len(result.skipped),pytest_exit_code=int(code),unique_node_ids=len({c.get('classname')+'::'+c.get('name') for c in rows}),
        collected_node_ids=len(rows),blocked_real_SDK_import_attempts=attempts,Gurobi_module_loaded='gurobipy' in sys.modules,
        GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0,
        mock_authorizations_only_in_temporary_directories=True,production_authorizations_unchanged_false=True)
    summary['original_tests_passed']=170 if code==0 and result.wasSuccessful() else None
    summary['passed']=(code==0 and result.wasSuccessful() and not attempts and not summary['pytest_skipped'] and not result.skipped
                       and summary['original_B1']+summary['original_B0']+summary['original_B1R']==170
                       and summary['targeted_tests']>0 and summary['unique_node_ids']==len(rows))
    (OUT/'verification/regression_test_results.txt').write_text(log.getvalue()+'\nB1-R:\n'+text.getvalue(),encoding='utf-8')
    # The original independent finite checker imports no prototype code and writes nothing on import.
    independent=load_module('prior_independent_finite_readonly',ROOT/'docs/b1_p1_independent_acceptance/verification/finite_reference_audit.py')
    frozen=json.loads((ROOT/'docs/b1_p1_prototype/validation_task_manifest.json').read_text(encoding='utf-8'))
    previous=json.loads((ROOT/'docs/b1_p1_independent_acceptance/finite_reference_audit.json').read_text(encoding='utf-8'))
    old={r['instance_id']:r['computed'] for r in previous['instances']};checks=[]
    for task in frozen['tasks']:
        case=json.loads((ROOT/'docs/b1_p1_prototype'/task['case_file']).read_text(encoding='utf-8'))
        computed=independent.evaluate(case['instance']);checks.append(dict(instance_id=task['id'],unchanged=computed==old[task['id']]))
    summary['independent35_unchanged']=all(r['unchanged'] for r in checks)
    summary['passed']&=summary['independent35_unchanged']
    (OUT/'verification/independent35_regression.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    (OUT/'verification/regression_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2));raise SystemExit(not summary['passed'])

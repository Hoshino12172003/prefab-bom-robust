"""Run only no-solver checks, with a process-wide SDK import tripwire."""
import builtins
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import time
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT))
original_import=builtins.__import__;attempts=[]


def guarded_import(name,*args,**kwargs):
    if name=='gurobipy' or name.startswith('gurobipy.'):
        attempts.append(name);raise AssertionError('Gurobi import forbidden in B1-P1 development')
    return original_import(name,*args,**kwargs)


if __name__=='__main__':
    if 'gurobipy' in sys.modules:raise RuntimeError('solver already loaded')
    started=time.perf_counter();builtins.__import__=guarded_import
    try:
        import pytest
        log=io.StringIO()
        with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            code=pytest.main([str(ROOT/'tests/test_b1_p1.py'),str(ROOT/'tests/test_b0_parametric.py'),'-q',
                              '--junitxml='+str(OUT/'verification/pytest_results.xml')])
        legacy=ROOT/'docs/b1_architecture_refinement/verification/verify_refinement.py'
        spec=importlib.util.spec_from_file_location('b1r_readonly_reference_checks',legacy)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(module.TheoryTests))
        cases=list(ET.parse(OUT/'verification/pytest_results.xml').getroot().iter('testcase'))
        report=dict(B1_P1_tests=sum('test_b1_p1' in c.get('classname','') for c in cases),
                    B0_regression_tests=sum('test_b0_parametric' in c.get('classname','') for c in cases),
                    B1_R_math_regression_tests=result.testsRun,pytest_exit_code=int(code),
                    legacy_failures=len(result.failures),legacy_errors=len(result.errors),
                    legacy_finite_check_counts=module.COUNTS,SDK_import_attempts=attempts,
                    Gurobi_module_loaded='gurobipy' in sys.modules,Gurobi_initializations=0,optimize_calls=0,ML_fits=0,
                    elapsed_seconds=round(time.perf_counter()-started,3))
        report['passed']=code==0 and result.wasSuccessful() and not attempts and not report['Gurobi_module_loaded']
        (OUT/'verification/no_solver_test_results.txt').write_text(log.getvalue()+'\nB1-R legacy checks (read-only import):\n'+stream.getvalue(),encoding='utf-8')
        (OUT/'verification/no_solver_test_summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(report,ensure_ascii=False,indent=2))
        raise SystemExit(not report['passed'])
    finally:
        builtins.__import__=original_import

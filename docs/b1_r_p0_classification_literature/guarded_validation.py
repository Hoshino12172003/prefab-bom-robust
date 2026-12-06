"""Run the authorized finite audit with forbidden library imports blocked."""
import json,runpy,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
counts={'forbidden_import_attempts':0,'NEW_GUROBI_INITIALIZATIONS':0,'NEW_OPTIMIZE_CALLS':0,'ML_FITS':0}
def audit(event,args):
    if event=='import' and args[0].split('.')[0] in {'gurobipy','gurobi','sklearn','tensorflow','torch','xgboost','lightgbm'}:
        counts['forbidden_import_attempts']+=1
        raise RuntimeError('Forbidden solver/ML import in P0 audit: '+args[0])
def profile(frame,event,arg):
    if event=='call':
        name=frame.f_code.co_name
        if name=='optimize':counts['NEW_OPTIMIZE_CALLS']+=1;raise RuntimeError('Forbidden optimize call')
        if name in {'fit','fit_transform','partial_fit'}:counts['ML_FITS']+=1;raise RuntimeError('Forbidden ML fit call')
sys.addaudithook(audit);sys.setprofile(profile)
runpy.run_path(str(OUT/'recompute.py'),run_name='__main__')
suite=unittest.defaultTestLoader.discover(str(OUT),pattern='test_*.py')
with (OUT/'evidence/unit_test_output.txt').open('w',encoding='utf-8') as f:
    result=unittest.TextTestRunner(stream=f,verbosity=2).run(suite)
sys.setprofile(None)
counts.update(tests_run=result.testsRun,test_failures=len(result.failures),test_errors=len(result.errors),passed=result.wasSuccessful(),
              method='in-process import audit and Python call profiler; no solver or ML library loaded',
              library_loaded=[n for n in sys.modules if n.split('.')[0] in {'gurobipy','gurobi','sklearn','tensorflow','torch','xgboost','lightgbm'}])
(OUT/'evidence/execution_guard.json').write_text(json.dumps(counts,indent=2)+'\n',encoding='utf-8')
print(json.dumps(counts,indent=2));assert result.wasSuccessful() and not counts['library_loaded']

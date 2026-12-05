"""Verify shipped CLI contracts with an SDK-import tripwire; never authorize."""
import contextlib
import importlib.abc
import io
import json
import os
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
os.chdir(ROOT);attempts=[]


class BlockSDK(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='gurobipy' or fullname.startswith('gurobipy.'):
            attempts.append(fullname);raise AssertionError('Gurobi forbidden')


def invoke(module,args,denied=False):
    buffer=io.StringIO();error=None
    sys.argv=[module,*args]
    with contextlib.redirect_stdout(buffer),contextlib.redirect_stderr(buffer):
        try:runpy.run_module(module,run_name='__main__')
        except PermissionError as exc:error=str(exc)
    assert (error is not None)==denied,(module,args,error)
    return dict(module=module,arguments=args,output=buffer.getvalue(),authorization_denied=denied,error=error)


if __name__=='__main__':
    assert 'gurobipy' not in sys.modules;sys.meta_path.insert(0,BlockSDK())
    protocol='docs/b1_p1_targeted_remediation/gate1_protocol.json'
    auth='docs/b1_p1_targeted_remediation/gate1_authorization.json'
    run='experiments/b1_p1/gate1_runs/B1-P1-R1-GATE1-001'
    assert not (ROOT/run).exists()
    records=[invoke('prefab_b1_p1.gate1',['dry-run','--root','.', '--protocol',protocol,'--authorization',auth]),
        invoke('prefab_b1_p1.cli',['dry-run','--directory','docs/b1_p1_targeted_remediation/gate1']),
        invoke('prefab_b1_p1.gate1',['status','--protocol',protocol,'--run-directory',run]),
        invoke('prefab_b1_p1.gate1',['run','--root','.', '--protocol',protocol,'--authorization',auth,'--run-directory',run],True)]
    assert not attempts and 'gurobipy' not in sys.modules and not (ROOT/run).exists()
    assert json.loads((ROOT/auth).read_text(encoding='utf-8'))['execution_authorized'] is False
    result=dict(passed=True,records=records,real_run_directory_created=False,SDK_import_attempts=attempts,
        GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0,execution_authorized=False)
    (OUT/'verification/entrypoint_checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(passed=True,entrypoints_checked=4,authorization_denied_before_SDK=True,run_directory_created=False)))

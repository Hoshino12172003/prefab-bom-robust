"""Static identity/scaling checks plus actual CLI dry-run and denied execution."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from prefab_b1_p1.synthetic import build_case
from prefab_b1_p1.execution import code_identity,scaled


if __name__=='__main__':
    manifest=json.loads((OUT/'validation_task_manifest.json').read_text(encoding='utf-8'))
    assert manifest['code_sha256']==code_identity()
    models=[]
    for task in manifest['tasks']:
        case=json.loads((OUT/task['case_file']).read_text(encoding='utf-8'));model=build_case(case)
        assert model.fingerprint()==task['model_sha256']
        assert len({n for n,e,s in model.rows})==len(model.rows)
        for _,e,_ in model.rows:scaled(e)
        for _,e in model.objectives:scaled(e)
        models.append(dict(instance_id=task['id'],sha256=model.fingerprint(),exact_scaling='PASS',**model.statistics()))
    environment=dict(os.environ,PYTHONPATH=str(ROOT/'src'),PYTHONDONTWRITEBYTECODE='1')
    command=[sys.executable,'-m','prefab_b1_p1.cli']
    dry=subprocess.run(command+['dry-run','--directory','docs/b1_p1_prototype'],cwd=ROOT,env=environment,capture_output=True,text=True)
    (OUT/'verification/cli_dry_run.txt').write_text(dry.stdout+dry.stderr,encoding='utf-8')
    assert dry.returncode==0,(dry.stdout,dry.stderr)
    probe=OUT/'not_authorized_probe'
    assert not probe.exists()
    denied=subprocess.run(command+['execute','--directory','docs/b1_p1_prototype','--case','no_risk','--output',str(probe)],
                          cwd=ROOT,env=environment,capture_output=True,text=True)
    (OUT/'verification/cli_false_authorization.txt').write_text(denied.stdout+denied.stderr,encoding='utf-8')
    assert denied.returncode!=0 and 'PermissionError' in denied.stderr and not probe.exists()
    result=dict(models_checked=len(models),all_model_fingerprints_match=True,all_integer_scaling_checks_pass=True,
                dry_run=json.loads(dry.stdout),authorization_gate='PASS_DENIED_BEFORE_SDK_IMPORT_OR_OUTPUT_DIRECTORY',
                execution_authorized=False,optimize_calls=0,Gurobi_initializations=0)
    (OUT/'verification/static_delivery_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))

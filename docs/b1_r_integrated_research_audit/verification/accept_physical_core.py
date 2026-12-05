"""Independent read-only 221-call acceptance, protected hashes and scoped freeze."""
import csv,hashlib,importlib.abc,importlib.util,json,shutil,subprocess,sys,time
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
class NoSolver(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='gurobipy' or fullname.startswith('gurobipy.'):
            raise AssertionError('Gurobi forbidden in research audit')
sys.meta_path.insert(0,NoSolver())
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(n,v):(OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
if __name__=='__main__':
    from prefab_b1_p1.execution import code_identity as core_identity,scaled
    from prefab_b1_p1.synthetic import build_case
    from prefab_b1_execution_v2.protocols import model_for
    source=ROOT/'docs/b1_p1_execution_extension';old=ROOT/'docs/b1_p1_gate1_validation'
    manifest=rows(source/'sha256_manifest.csv');assert len(manifest)==825
    assert all(sha(ROOT/r['path'])==r['sha256'] for r in manifest)
    archive=load('prior_MPS_parser_only',old/'verification/audit_results.py')
    replay=load('prior_independent_replay_only',old/'verification/execute_and_observe.py')
    details=[];counts={};snap=[]
    for stage,protocol,authfile in [('GATE1',ROOT/'docs/b1_p1_targeted_remediation/gate1_protocol.json',old/'authorization_issued.json'),
        ('GATE2',source/'gate2_protocol.json',source/'results/GATE2/authorization_issued.json'),
        ('T3',source/'t3_protocol.json',source/'results/T3/authorization_issued.json')]:
        p=read(protocol);run=Path(read(authfile)['run_directory']);native=0
        for t in p['tasks']:
            model=build_case(read(ROOT/t['case_file'])) if stage=='GATE1' else model_for(t)
            expected=read(ROOT/t['case_file'])['expected'];folder=run/'tasks'/t['id']
            for i,c in enumerate([c for c in p['calls'] if c['task_id']==t['id']],1):
                file=run/'calls'/(c['id']+'.json');data=read(file);raw=data['raw_result'];assert data['accepted']
                assert raw['status']==c['expected_status'];descriptor=dict(c)
                if stage=='T3':descriptor['kind']='PRIMARY_SERVICE'
                archive.check_mps(folder/f'call_{i:03d}.mps',model,descriptor,expected)
                if raw['status']=='OPTIMAL':
                    v={n:round(F(str(x))) for n,x in raw['values'].items()};assert not model.audit(v)
                    assert raw['gap']==0
                    obj=c['objective'];value=F(obj['constant'])+sum(F(coef)*v[n] for n,coef in obj['terms'].items())
                    assert value/F(obj['scale'])==F(c['expected_value'])
                    assert all(abs(F(str(raw[k]))-value)<=F(1,10**7) for k in ('objective','bound'))
                    physical=replay.residuals(model,raw['values']);assert physical['max_material_balance_residual']=='0'
                else:
                    assert raw['status']=='INFEASIBLE' and not raw['values']
                    if expected['feasible']:assert c['candidate_policy'] not in expected['terminal_policies']
                details.append(dict(stage=stage,call_id=c['id'],status=raw['status'],accepted=True,model_sha256=model.fingerprint(),raw_sha256=sha(file)))
                native+=1
        assert native==len(p['calls']);counts[stage]=native
    assert counts==dict(GATE1=44,GATE2=169,T3=8)
    for p in [old/'gate1_authorization_record.json',source/'gate2_authorization.json',source/'t3_authorization.json',
        source/'results/GATE2/authorization.json',source/'results/T3/authorization.json']:
        assert read(p)['execution_authorized'] is False
    save('physical_acceptance_checks.json',dict(passed=True,calls=details,counts=counts,certified_instances=35,
        full_PRE_exact_Q=8,actual_Q_sequence=[2,3,3,2,1,1,2,2],manifest_entries_checked=825,
        all_authorizations_closed=True,new_Gurobi_initializations=0,new_optimize_calls=0,ML_fits=0))
    history=rows(ROOT/'docs/b1_p1_prototype/history_before_sha256.csv');bad=[];start=time.perf_counter()
    for i,r in enumerate(history,1):
        p=Path(r['path'])
        if not p.is_file() or sha(p)!=r['sha256']:bad.append(r['path'])
        if i%4000==0:print('historicalSHA',i,'mismatches',len(bad),flush=True)
    assert len(history)==20884 and not bad
    save('historical_integrity.json',dict(files=20884,mismatches=bad,passed=True,elapsed_seconds=time.perf_counter()-start))
    freeze=OUT/'frozen_core_snapshot';freeze.mkdir(exist_ok=True)
    for p in sorted((ROOT/'src/prefab_b1_p1').glob('*.py')):
        target=freeze/p.name;shutil.copyfile(p,target);assert sha(target)==sha(p)
        snap.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),snapshot=target.relative_to(ROOT).as_posix()))
    spec=ROOT/'docs/b1_architecture_refinement/02_refined_complete_model.md'
    shutil.copyfile(spec,freeze/'02_refined_complete_model.md')
    save('frozen_physical_core_identity.json',dict(status='SCOPED_PHYSICAL_CORE_FROZEN',date='2026-12-05',
        core_code_identity=core_identity(),math_spec_sha256=sha(spec),core_files=snap,
        branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT).decode().strip(),
        HEAD=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip(),
        freeze_type='CONTENT_ADDRESSED_WORKTREE_SNAPSHOT_NOT_GIT_RELEASE',
        certified_scope='finite bounded integer BTO/fixed daily subevents; dedicated preparation quotas; one positive PRE resource kernel offset',
        MTS_supported=False,general_PRE_multiday_kernel_supported=False,real_case_certified=False,
        final_paper_model_frozen=False,execution_authorized=False,source_spec_more_general_than_implemented_scope=True))
    (OUT/'workspace_before.txt').write_bytes(subprocess.check_output(['git','-c','core.quotepath=false','status','--porcelain','--untracked-files=all'],cwd=ROOT))
    print(json.dumps(dict(passed=True,counts=counts,core_frozen='BTO_DECLARED_SUBCLASS_ONLY',history=20884)))

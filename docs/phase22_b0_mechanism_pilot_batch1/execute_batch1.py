"""Execute only frozen Batch 1. Frozen mathematical/execution sources unchanged."""
import csv,gzip,json,os,shutil,subprocess,sys,threading,time,traceback
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from prefab_b0_efficiency.timing import Timers
from prefab_b0_mechanism.case_adapter import load_automotive_case,identity
from prefab_b0_mechanism.execution import runner
from prefab_b0_mechanism.execution.task_model import task_inputs,task_model
from prefab_b0_mechanism.execution.storage import digest,atomic_json
from prefab_b0_parametric.backend.mapping import compile_model
BASE=ROOT/'docs/phase22_b0_automotive_execution';OLD=ROOT/'docs/phase22_b0_automotive_anchor_validation';EFF=ROOT/'docs/phase22_b0_execution_efficiency';PILOT=ROOT/'docs/phase22_b0_mechanism_pilot'
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def rows(p):return list(csv.DictReader(Path(p).open(encoding='utf-8-sig',newline='')))
def dump(n,v):atomic_json(OUT/n,v)
def table(n,r,fields=None):
    with (OUT/n).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(r[0]));w.writeheader();w.writerows(r)
def main():
    assert not (OUT/'execution_evidence.json').exists() and not (OUT/'run_identity.json').exists(),'Existing attempt: no implicit restart'
    start=time.perf_counter();phases=[];samples=[];stop=threading.Event();timer=Timers(210);grant=dict(execution_authorized=False,scope='MECHANISM_PILOT_BATCH1_ONLY',phase='PRECHECK');dump('batch1_scoped_authorization.json',grant)
    def timed(phase,fn):
        t=time.perf_counter()
        try:return fn()
        finally:phases.append(dict(task=timer.task,phase=phase,seconds=time.perf_counter()-t))
    protected={r['path']:r['sha256'] for r in rows(OLD/'protected_input_sha256.csv')}
    for directory in (OLD,EFF):
        for r in rows(directory/'sha256_manifest.csv'):protected[str(ROOT/r['path'])]=r['sha256']
        protected[str(directory/'sha256_manifest.csv')]=digest(directory/'sha256_manifest.csv')
    def verify():
        for p,h in protected.items():assert digest(p)==h,p
    timed('all_protected_hashes',verify)
    table('protected_input_sha256.csv',[dict(path=p,sha256=h) for p,h in sorted(protected.items())])
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();assert head=='02143f46cab6e6a173a0f495e21b20d21311096f'
    (OUT/'workspace_status_before.txt').write_text(subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True,encoding='utf-8'),encoding='utf-8')
    for p,h in load(EFF/'execution_code_identity.json').items():assert digest(ROOT/p)==h
    latest=load(EFF/'supplemental_validation_decision.json');assert latest['OPTIMIZE_CALL_COUNT']==30 and latest['ANCHOR_REGRESSION']=='PASS'
    assert load(OLD/'automotive_anchor_validation_decision.json')['completed_certified_tasks']==11
    assert not load(EFF/'supplemental_solver_authorization.json')['execution_authorized'] and not load(BASE/'execution_authorization.json')['execution_authorized']
    test=subprocess.run([sys.executable,'-B','-m','pytest','-p','no:cacheprovider','-q','tests/test_b0_efficiency.py','tests/test_b0_parametric.py','tests/test_b0_backend.py','tests/test_b0_mechanism_adapter.py','tests/test_b0_automotive_execution.py'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace')
    (OUT/'startup_270_tests.txt').write_text(test.stdout+test.stderr,encoding='utf-8');assert test.returncode==0 and '270 passed' in test.stdout
    all_tasks={t['task_id']:t for t in load(PILOT/'frozen_pilot_task_specifications.json')};plan=[r for r in rows(EFF/'pilot_batch_task_plan.csv') if r['batch']=='1'];manifest={r['task_id']:r for r in rows(PILOT/'pilot_task_manifest.csv')}
    assert len(plan)==24 and len({r['task_id'] for r in plan})==24
    tasks=[all_tasks[r['task_id']] for r in plan]
    for t,r in zip(tasks,plan):assert identity(t)==r['task_sha256']==manifest[t['task_id']]['task_specification_sha256']
    assert sum(t['maximum_optimizer_calls'] for t in tasks)==306
    assert sum(t['maximum_optimizer_calls'] for t in all_tasks.values())==1420
    table('batch1_task_manifest.csv',[dict(task_id=t['task_id'],model=t['model'],config=json.dumps(t['config']),scenario_ids=json.dumps(t['scenario_ids']),maximum_calls=t['maximum_optimizer_calls'],task_sha256=identity(t),planned_action=r['reuse']) for t,r in zip(tasks,plan)])
    dump('frozen_batch1_tasks.json',tasks)
    import psutil
    cfg=load(BASE/'automotive_execution_config.json')
    def gate():runner.check_resources(cfg,psutil.virtual_memory().available,shutil.disk_usage(ROOT).free)
    gate();case=timed('case_load_once',lambda:load_automotive_case(ROOT,ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb'))
    assert (case.facts['BEV_VINs'],case.facts['BEV_groups'],case.facts['risk_profiles'])==(3003,28,55)
    dump('case_facts.json',case.facts)
    cfg['anchor_order']=[t['task_id'] for t in tasks];cfg['anchor_maximum_optimizer_calls']=210
    cfg['context_sha256_by_task']={t['task_id']:identity(task_inputs(case,t)[-1]) for t in tasks};dump('batch1_execution_config.json',cfg)
    oldrun=Path(load(OLD/'run_identity.json')['run_root']);results={};reuse=[];source_code=runner.source_code_identity(ROOT)
    for t,r in zip(tasks,plan):
        if not r['reuse'].startswith('ELIGIBLE'):continue
        tid=t['task_id'];timer.task=tid;gate();env=load(oldrun/(tid+'.checkpoint.json'));p=env['payload'];assert env['sha256']==identity(p) and p['status']=='CERTIFIED'
        for path,h in p['artifact_sha256'].items():assert digest(path)==h
        result=load(p['result_file']);assert result['task_specification_sha256']==identity(t) and result['source_code_sha256']==source_code
        m,c=timed('reuse_model_build',lambda:task_model(case,t,root=ROOT));compiled=timed('reuse_exact_model_identity',lambda:compile_model(m))
        assert compiled['model_sha256']==result['model_sha256'] and identity(c)==result['context_sha256']==cfg['context_sha256_by_task'][tid]
        assert result['configuration_sha256']==identity(load(BASE/'automotive_execution_config.json'))
        results[tid]=result;reuse.append(dict(task_id=tid,action='CERTIFIED_RESULT_REUSE',source_checkpoint=str(oldrun/(tid+'.checkpoint.json')),checkpoint_sha256=digest(oldrun/(tid+'.checkpoint.json')),result_file=p['result_file'],result_sha256=digest(p['result_file']),model_sha256=result['model_sha256'],context_sha256=result['context_sha256'],source_code_sha256=source_code))
        del m,c,compiled
    pending=[t for t in tasks if t['task_id'] not in results];cap=sum(t['maximum_optimizer_calls'] for t in pending)
    assert len(reuse)==7 and len(pending)==17 and cap==210
    table('historical_result_reuse_register.csv',reuse);timer.cap=cap
    runroot=ROOT/'experiments/b0_mechanism_batch1_runs'/time.strftime('%Y%m%d_%H%M%S');runroot.mkdir(parents=True,exist_ok=False)
    stage=Path('D:/b0_batch1_logs')/runroot.name;stage.mkdir(parents=True,exist_ok=False)
    code={str(Path(__file__).relative_to(ROOT)):digest(__file__),'src/prefab_b0_efficiency/timing.py':digest(ROOT/'src/prefab_b0_efficiency/timing.py')}
    dump('run_identity.json',dict(runroot=str(runroot),stage_root=str(stage),HEAD=head,code=code,new_call_cap=cap,reuse_count=7))
    gate();dump('environment_preflight.json',dict(Python=sys.version,executable=sys.executable,platform=__import__('platform').platform(),CPU=__import__('platform').processor(),logical_CPUs=os.cpu_count(),physical_CPUs=psutil.cpu_count(logical=False),total_RAM=psutil.virtual_memory().total,available_RAM=psutil.virtual_memory().available,free_disk=shutil.disk_usage(ROOT).free,parameters=cfg['gurobi_parameters'],environment_optimize_calls=0))
    import gurobipy as gp
    assert list(gp.gurobi.version())==cfg['required_solver_version']
    with gp.Env(empty=True) as env:
        env.setParam('LogFile',str(stage/'license_probe.log'));env.setParam('LogToConsole',0);env.start()
    shutil.copyfile(stage/'license_probe.log',runroot/'license_probe.log');assert digest(stage/'license_probe.log')==digest(runroot/'license_probe.log');(stage/'license_probe.log').unlink()
    grant.update(execution_authorized=True,phase='EXECUTION',authorization_source='USER_ATTACHMENT_2b84c1c0-aaa7-468c-85fa-65cc9b384b07',maximum_total_optimizer_calls=cap,configuration_sha256=identity(cfg),source_code_sha256=source_code,network_identity=case.facts['network_sha256'],risk_catalog_sha256=case.facts['risk_catalog_sha256'],task_sha256={t['task_id']:identity(t) for t in pending},engineering_code=code)
    dump('batch1_scoped_authorization.json',grant)
    def monitor():
        p=psutil.Process()
        while not stop.wait(.1):
            members=[p]+p.children(recursive=True)
            sample=dict(task=timer.task,wall=time.perf_counter()-start,RSS=sum(x.memory_info().rss for x in members if x.is_running()),available=psutil.virtual_memory().available,calls=timer.calls)
            samples.append(sample)
            if len(samples)%10==0:dump('live_resources.json',sample)
    th=threading.Thread(target=monitor,daemon=True);th.start();error=None;executed=[];execution_start=time.perf_counter()
    try:
        with timer.installed():
            for t in pending:
                tid=t['task_id'];timer.task=tid;gate()
                assert load(OUT/'batch1_scoped_authorization.json')['execution_authorized'] is True
                assert all(digest(ROOT/p)==h for p,h in code.items())
                m,c=timed('model_build',lambda:task_model(case,t,root=ROOT))
                r=timed('task_inclusive',lambda:runner.execute_authorized(m,c,t,cfg,grant,runroot,stage,ROOT))
                assert r['certified'];results[tid]=r;executed.append(tid)
                # Model relationships are checked before admitting later tasks.
                if t['risk_set']=='ALL55' and t['model']!='A':assert results['OPT_006']['service_scaled']>=r['service_scaled'],'A/B0 relaxation anomaly'
                for design in rows(PILOT/'M1_reachability_design.csv'):
                    pair=json.loads(design['models_and_task_ids']);a,b=results.get(pair['P0']),results.get(pair['P1'])
                    if a and b:assert all(a[k]==b[k] for k in ('service_scaled','service_scale','cost_scaled','cost_scale','R1_ranges','R1_aggregate_ranges')),'P0/P1 anchor relation anomaly'
                dump('live_progress.json',dict(certified_tasks=len(results),reused=7,newly_certified=executed,new_calls=timer.calls,new_call_cap=cap,last_task=tid,wall_seconds=time.perf_counter()-start))
                print(tid,'service',r['service_scaled'],'cost',str(F(r['cost_scaled'],r['cost_scale'])),'calls',timer.calls,flush=True)
                del m,c,r
        assert len(results)==24 and timer.calls==cap
    except BaseException as exc:error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
    finally:
        stop.set();th.join();grant.update(execution_authorized=False,closed_reason='COMPLETED_OR_STOPPED');dump('batch1_scoped_authorization.json',grant)
        table('runtime_phase_events.csv',phases+timer.records)
        dump('execution_evidence.json',dict(results=results,executed=executed,reused=[r['task_id'] for r in reuse],error=error,calls=timer.calls,call_cap=cap,total_wall=time.perf_counter()-start,execution_wall=time.perf_counter()-execution_start,runroot=str(runroot),stage_root=str(stage),samples=samples))
        verify()
    if error:raise RuntimeError(error)
if __name__=='__main__':main()

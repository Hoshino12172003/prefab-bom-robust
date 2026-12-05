"""Frozen supplemental scope. No full pilot dispatch. Execute once, fail closed."""
import copy,csv,gzip,hashlib,importlib.util,json,os,shutil,statistics,subprocess,sys,threading,time
from collections import defaultdict
from dataclasses import asdict
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from prefab_b0_efficiency.timing import Timers
from prefab_b0_mechanism.case_adapter import load_automotive_case,identity
from prefab_b0_mechanism.execution import runner,controller
from prefab_b0_mechanism.execution.task_model import task_model
from prefab_b0_mechanism.execution.storage import digest,atomic_json,CheckpointStore
from prefab_b0_parametric.backend.mapping import compile_model,check_primal

OLD=ROOT/'docs/phase22_b0_automotive_anchor_validation'
BASE=ROOT/'docs/phase22_b0_automotive_execution'
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def gz(p):
    with gzip.open(p,'rt',encoding='utf-8') as f:return json.load(f)
def table(name,rows,fields=None):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)
def dump(n,v):atomic_json(OUT/n,v)
def source_result(oldrun,tid):
    e=load(oldrun/(tid+'.checkpoint.json'));p=e['payload'];assert e['sha256']==identity(p) and p['status']=='CERTIFIED'
    for path,sha in p['artifact_sha256'].items():assert digest(path)==sha,path
    return load(p['result_file'])

def main():
    assert not (OUT/'supplemental_validation_decision.json').exists(),'No automatic repeat of completed/stopped scope'
    assert not (OUT/'run_evidence.json').exists(),'Existing attempt requires review; no implicit repeat'
    dump('supplemental_solver_authorization.json',dict(execution_authorized=False,scope='RISK_RECOURSE_CROSSCHECK_AND_REGRESSION_ONLY',phase='PRECHECK'))
    begin=time.perf_counter(); timings=[]
    def timed(label,fn):
        t=time.perf_counter()
        try:return fn()
        finally:timings.append(dict(task='SETUP',phase=label,seconds=time.perf_counter()-t))
    def baseline():
        assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()=='02143f46cab6e6a173a0f495e21b20d21311096f'
        for row in csv.DictReader((OLD/'protected_input_sha256.csv').open(encoding='utf-8-sig')):assert digest(row['path'])==row['sha256']
        for row in csv.DictReader((OLD/'sha256_manifest.csv').open(encoding='utf-8-sig')):assert digest(ROOT/row['path'])==row['sha256']
        d=load(OLD/'automotive_anchor_validation_decision.json');assert d['actual_optimize_calls']==111 and d['completed_certified_tasks']==11 and d['protected_files_verified']==17676
        assert not load(BASE/'execution_authorization.json')['execution_authorized']
    timed('protected_hash_verification',baseline)
    oldrun=Path(load(OLD/'run_identity.json')['run_root']); old={n:source_result(oldrun,n) for n in ['OPT_002','OPT_003','OPT_014']}
    code={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),*sorted((ROOT/'src/prefab_b0_efficiency').glob('*.py'))]}
    dump('execution_code_identity.json',code)
    cp=subprocess.run([sys.executable,'-B','-m','pytest','-p','no:cacheprovider','-q','tests/test_b0_efficiency.py','tests/test_b0_parametric.py','tests/test_b0_backend.py','tests/test_b0_mechanism_adapter.py','tests/test_b0_automotive_execution.py'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace')
    (OUT/'regression_tests.txt').write_text(cp.stdout+cp.stderr,encoding='utf-8');assert cp.returncode==0
    case=timed('case_load_once',lambda:load_automotive_case(ROOT,ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb'))
    assert (case.facts['BEV_VINs'],case.facts['BEV_groups'],case.facts['risk_profiles'])==(3003,28,55)
    anchors={t['task_id']:t for t in load(BASE/'frozen_anchor_tasks.json')}
    tasks=[]
    # The existing frozen multi-risk smoke task already names these structural
    # S3/LONG/GRADUAL representatives; no Q is consulted for risk selection.
    for layer in ('L1','L2','L3'):
        for mode in ('NEW','LEGACY'):
            t=copy.deepcopy(anchors['EVAL_166']);t.update(task_id=f'XC_{layer}_{mode}',scenario_ids=[layer+'_S3_LONG_GRADUAL'],number_of_scenarios=1,
                first_stage_source='OPT_003::secondary_cost_witness',model='P1_FIXED_ALL_PRE' if mode=='NEW' else 'LEGACY_FIXED_RECOURSE',
                kind='FIXED_PREPARATION_EVALUATION' if mode=='NEW' else 'LEGACY_FIXED_RECOURSE_CROSSCHECK')
            tasks.append(t)
    tasks.extend(copy.deepcopy(anchors[n]) for n in ('OPT_002','OPT_003'))
    assert sum(t['maximum_optimizer_calls'] for t in tasks)==30
    table('supplemental_task_manifest.csv',[dict(task_id=t['task_id'],kind=t['kind'],scenario_ids=json.dumps(t['scenario_ids']),source=t['first_stage_source'],maximum_calls=t['maximum_optimizer_calls'],task_sha256=identity(t),selection_rule='Existing frozen smoke S3_LONG_GRADUAL; old OPT_003 full PRE source; no Q selection') for t in tasks])
    dump('frozen_supplemental_tasks.json',tasks)
    cfg=load(BASE/'automotive_execution_config.json');cfg['anchor_order']=[t['task_id'] for t in tasks];cfg['anchor_maximum_optimizer_calls']=30
    cfg['context_sha256_by_task']={}
    models={}
    for t in tasks:
        source=old['OPT_003']['fixed_preparation_source'] if t['task_id'].startswith('XC_') else None
        m,c=timed('task_specification_build',lambda:task_model(case,t,source=source,source_sha256=identity(source) if source else None,root=ROOT))
        models[t['task_id']]=(m,c)
        cfg['context_sha256_by_task'][t['task_id']]=identity({k:v for k,v in c.items() if k not in ('fixed_source_sha256','fixed_policy','fixed_preparation_exposure')})
    dump('supplemental_execution_config.json',cfg)
    # Repeated NR replay isolates the actual previous observer callback against
    # the identical exact routines with targeted timers; files never overwritten.
    compiled=timed('replay_compile',lambda:compile_model(models['OPT_003'][0]))
    archive=Path(old['OPT_003']['artifact_directory']); raw=gz(archive/'primary_service.raw.json.gz')
    assert compiled['model_sha256']==old['OPT_003']['model_sha256']
    spec=importlib.util.spec_from_file_location('old_observer',OLD/'run_validation.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    replay=[];reference=None
    for repeat in range(3):
        for variant in ('original_global_profiler','targeted_timers'):
            obs=mod.Observer();clock=time.perf_counter();phase={}
            if variant=='original_global_profiler':sys.setprofile(obs.profile)
            try:
                start=time.perf_counter(); values,rounded=check_primal(compiled,raw['snapshot']['values']);phase['exact_matrix_seconds']=time.perf_counter()-start
                start=time.perf_counter();physical=controller.certify_witness(models['OPT_003'][1],values);optimal=controller.certify_optimum(raw['snapshot'],raw['objective'],rounded);phase['certification_seconds']=time.perf_counter()-start
                if reference is None:reference=(physical,optimal)
                assert reference==(physical,optimal)
                # Identical complete raw record serialization, same compression.
                target=OUT/f'replay_{repeat}_{variant}.json.gz'
                start=time.perf_counter()
                with gzip.open(target,'wt',encoding='utf-8') as f:json.dump(raw,f,ensure_ascii=False,allow_nan=False)
                phase['export_seconds']=time.perf_counter()-start
                start=time.perf_counter();sha=digest(target);phase['hash_seconds']=time.perf_counter()-start
                import psutil
                start=time.perf_counter();psutil.Process().memory_info();psutil.virtual_memory();phase['monitor_probe_seconds']=time.perf_counter()-start
                bad=dict(values);bad['x_C']+=1
                try:controller.certify_witness(models['OPT_003'][1],bad)
                except ValueError:pass
                else:raise AssertionError('corrupt preparation accepted')
            finally:sys.setprofile(None)
            replay.append(dict(repeat=repeat,variant=variant,total_seconds=time.perf_counter()-clock,**phase,certificate_sha256=identity(reference),raw_roundtrip_equal=gz(target)==raw,archive_sha256=sha))
    table('replay_performance_comparison.csv',replay)
    dump('replay_freeze.json',dict(task='OPT_003 primary_service',raw_sha256=digest(archive/'primary_service.raw.json.gz'),repetitions=3,scope='NR only; entire 55-scenario speedup is not inferred',all_certificates_equal=True,corrupt_preparation_rejected=True))
    runroot=ROOT/'experiments/b0_execution_efficiency'/time.strftime('%Y%m%d_%H%M%S');runroot.mkdir(parents=True,exist_ok=False)
    stage=Path('D:/b0_efficiency_logs')/runroot.name;stage.mkdir(parents=True,exist_ok=False)
    import psutil
    runner.check_resources(cfg,psutil.virtual_memory().available,shutil.disk_usage(runroot).free)
    dump('environment_preflight.json',dict(Python=sys.version,executable=sys.executable,CPU=__import__('platform').processor(),available_RAM=psutil.virtual_memory().available,free_disk=shutil.disk_usage(runroot).free,parameters=cfg['gurobi_parameters'],environment_optimize_calls=0))
    import gurobipy as gp
    assert list(gp.gurobi.version())==cfg['required_solver_version']
    with gp.Env(empty=True) as env:
        env.setParam('LogFile',str(stage/'license_probe.log'));env.setParam('LogToConsole',0);env.start()
    shutil.copyfile(stage/'license_probe.log',runroot/'license_probe.log');assert digest(stage/'license_probe.log')==digest(runroot/'license_probe.log');(stage/'license_probe.log').unlink()
    grant=dict(execution_authorized=True,scope='RISK_RECOURSE_CROSSCHECK_AND_REGRESSION_ONLY',maximum_total_optimizer_calls=30,
        authorization_source='USER_ATTACHMENT_ce6d6e47-a487-4007-96a1-35aa6980d4ff',configuration_sha256=identity(cfg),source_code_sha256=runner.source_code_identity(ROOT),network_identity=case.facts['network_sha256'],risk_catalog_sha256=case.facts['risk_catalog_sha256'],task_sha256={t['task_id']:identity(t) for t in tasks},engineering_code_sha256=identity(code))
    dump('supplemental_solver_authorization.json',grant)
    timer=Timers(30);results={};error=None;samples=[];stop=threading.Event()
    def monitor():
        p=psutil.Process()
        while not stop.wait(.1):
            members=[p]+p.children(recursive=True)
            samples.append(dict(task=timer.task,seconds=time.perf_counter()-begin,RSS=sum(x.memory_info().rss for x in members if x.is_running()),available=psutil.virtual_memory().available))
    th=threading.Thread(target=monitor,daemon=True);th.start()
    try:
        with timer.installed():
            for task in tasks:
                tid=task['task_id'];timer.task=tid
                assert all(digest(ROOT/p)==sha for p,sha in code.items())
                assert load(OUT/'supplemental_solver_authorization.json')['execution_authorized'] is True
                m,c=models[tid];clock=time.perf_counter()
                result=runner.execute_authorized(m,c,task,cfg,grant,runroot,stage,ROOT)
                timer.records.append(dict(task=tid,phase='task_inclusive',seconds=time.perf_counter()-clock))
                assert result['certified'];results[tid]=result
                if tid.endswith('LEGACY'):
                    assert result['service_scaled']==results[tid.replace('LEGACY','NEW')]['service_scaled'],'Original/new service disagreement'
                if tid in old:
                    assert all(result[k]==old[tid][k] for k in ('service_scaled','service_scale','cost_scaled','cost_scale','R0_ranges','R1_ranges','R1_aggregate_ranges')),'Anchor regression mismatch'
                dump('live_progress.json',dict(completed=list(results),calls=timer.calls,last_task=tid,wall_seconds=time.perf_counter()-begin))
                print(tid,result['service_scaled'],'calls',timer.calls,flush=True)
        assert timer.calls==30 and len(results)==8
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=__import__('traceback').format_exc())
    finally:
        stop.set();th.join();grant['execution_authorized']=False;grant['closed_reason']='COMPLETED_OR_STOPPED';dump('supplemental_solver_authorization.json',grant)
        dump('run_evidence.json',dict(results=results,error=error,calls=timer.calls,runroot=str(runroot),stage_root=str(stage),samples=samples,wall_seconds=time.perf_counter()-begin))
        table('runtime_phase_breakdown.csv',timings+timer.records)
    if error:raise RuntimeError(error)

if __name__=='__main__':main()

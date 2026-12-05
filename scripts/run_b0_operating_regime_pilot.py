"""Execute only the independently frozen operating-regime pilot scope."""
import argparse,csv,json,sys,time,threading,subprocess,shutil,traceback,platform,os
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from prefab_b0_mechanism.case_adapter import load_automotive_case,identity
from prefab_b0_mechanism.execution import runner,storage
from prefab_b0_mechanism.execution.storage import atomic_json,digest
from prefab_b0_operating_regime.design import build
from prefab_b0_efficiency.timing import Timers
A=ROOT/'docs/phase22_b0_operating_regime_pilot'


def load(path):return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--execute-scoped-pilot',action='store_true');args=parser.parse_args()
    if not args.execute_scoped_pilot:raise PermissionError('Explicit scoped execution flag required')
    assert not (A/'run_identity.json').exists(),'Existing execution scope: preserve cumulative calls;no implicit restart'
    start=time.perf_counter();config=load(A/'execution_config.json');tasks=load(A/'frozen_tasks.json');sources=load(A/'frozen_policy_sources.json');receipt=load(A/'freeze_receipt.json')
    assert identity(config)==receipt['config_sha256'] and identity(sources)==receipt['policy_sources_sha256']
    assert sum(t['maximum_optimizer_calls'] for t in tasks)==54 and len(tasks)==21
    for row in csv.DictReader((A/'protected_input_sha256.csv').open(encoding='utf-8-sig')):assert digest(row['path'])==row['sha256'],row['path']
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()=='02143f46cab6e6a173a0f495e21b20d21311096f'
    case=load_automotive_case(ROOT,ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb')
    import psutil,gurobipy as gp
    assert list(gp.gurobi.version())==config['required_solver_version']
    runner.check_resources(config,psutil.virtual_memory().available,shutil.disk_usage(ROOT).free)
    run=ROOT/'experiments/b0_operating_regime_runs'/time.strftime('%Y%m%d_%H%M%S');run.mkdir(parents=True,exist_ok=False)
    stage=Path('D:/b0_operating_logs')/run.name;stage.mkdir(parents=True,exist_ok=False)
    atomic_json(A/'environment_preflight.json',dict(Python=sys.version,executable=sys.executable,platform=platform.platform(),CPU=platform.processor(),logical_CPUs=os.cpu_count(),physical_CPUs=psutil.cpu_count(logical=False),RAM=psutil.virtual_memory().total,available_RAM=psutil.virtual_memory().available,free_disk=shutil.disk_usage(ROOT).free,gurobi_version=list(gp.gurobi.version()),parameters=config['gurobi_parameters'],single_worker=True,environment_probe_optimize_calls=0))
    with gp.Env(empty=True) as env:
        env.setParam('LogFile',str(stage/'license.log'));env.setParam('LogToConsole',0);env.start()
    shutil.copyfile(stage/'license.log',run/'license.log');assert digest(stage/'license.log')==digest(run/'license.log');(stage/'license.log').unlink()
    codefiles=[Path(__file__),ROOT/'scripts/prepare_b0_operating_regime_pilot.py',ROOT/'tests/test_b0_operating_regime.py',*sorted((ROOT/'src/prefab_b0_operating_regime').glob('*.py')),ROOT/'src/prefab_b0_efficiency/timing.py']
    code={str(p.relative_to(ROOT)):digest(p) for p in codefiles}
    frozen={str(p.relative_to(ROOT)):digest(p) for p in (A/'frozen_tasks.json',A/'frozen_policy_sources.json',A/'execution_config.json',A/'operating_regime_protocol.md',A/'freeze_receipt.json')}
    atomic_json(A/'run_identity.json',dict(runroot=str(run),stage_root=str(stage),HEAD=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),engineering_code=code,frozen_files=frozen))
    grant=dict(execution_authorized=True,scope='OPERATING_REGIME_AND_BUDGET_COVERAGE_PILOT_ONLY',authorization_source='USER_ATTACHMENT_427ad86b-607b-4143-b750-be82ff209d76',maximum_total_optimizer_calls=60,planned_calls=54,configuration_sha256=identity(config),source_code_sha256=runner.source_code_identity(ROOT),task_sha256={t['task_id']:identity(t) for t in tasks},engineering_code=code)
    atomic_json(A/'scoped_solver_authorization.json',grant)
    timer=Timers(60);results={};error=None;events=[];samples=[];stop=threading.Event()
    def monitor():
        process=psutil.Process()
        while not stop.wait(.1):
            members=[process]+process.children(recursive=True)
            samples.append(dict(task=timer.task,wall=time.perf_counter()-start,RSS=sum(p.memory_info().rss for p in members if p.is_running()),available=psutil.virtual_memory().available))
    thread=threading.Thread(target=monitor,daemon=True);thread.start();execution_start=time.perf_counter()
    try:
        with ExitStack() as stack:
            stack.enter_context(timer.installed())
            for module,name,label in ((storage,'atomic_json','checkpoint_atomic_write'),(runner.json,'dump','JSON_serialization'),(gp.Model,'write','native_model_export')):
                stack.enter_context(patch.object(module,name,timer.wrap(getattr(module,name),label)))
            for task in tasks:
                tid=task['task_id'];timer.task=tid
                assert load(A/'scoped_solver_authorization.json')['execution_authorized'] is True
                for p,h in (code|frozen).items():assert digest(ROOT/p)==h,p
                runner.check_resources(config,psutil.virtual_memory().available,shutil.disk_usage(run).free)
                source=sources[task['first_stage_source'].split('::')[0]] if task['first_stage_source'] else None
                begin=time.perf_counter();model,context=build(case,task,source);events.append(dict(task=tid,phase='model_build',seconds=time.perf_counter()-begin))
                current=dict(grant,network_identity=context['network_identity'],risk_catalog_sha256=context['risk_catalog_sha256'])
                begin=time.perf_counter();result=runner.execute_authorized(model,context,task,config,current,run,stage,ROOT);events.append(dict(task=tid,phase='task_inclusive',seconds=time.perf_counter()-begin))
                assert result['certified'] and result['native_optimize_invocations']==task['maximum_optimizer_calls']
                results[tid]=result
                if task['kind']=='FIXED_PREPARATION_EVALUATION' and not tid.endswith('__NR'):assert result['service_scaled']<=results[tid.rsplit('__',1)[0]+'__NR']['service_scaled']
                atomic_json(A/'live_progress.json',dict(completed=list(results),current_query=tid,calls=timer.calls,cap=60,planned_calls=54,pending=len(tasks)-len(results),wall_seconds=time.perf_counter()-start))
                print(tid,'Q',result['service_scaled'],'calls',timer.calls,flush=True)
                del model,context,result
        assert len(results)==21 and timer.calls==54
    except BaseException as exc:error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
    finally:
        stop.set();thread.join();grant.update(execution_authorized=False,closed_reason='COMPLETED_OR_STOPPED');atomic_json(A/'scoped_solver_authorization.json',grant)
        atomic_json(A/'execution_evidence.json',dict(results=results,error=error,calls=timer.calls,cap=60,planned_calls=54,wall_seconds=time.perf_counter()-start,execution_wall_seconds=time.perf_counter()-execution_start,runroot=str(run),stage_root=str(stage),samples=samples,environment_only_probe_count=1,environment_probe_optimize_calls=0))
        records=events+timer.records
        with (A/'runtime_phase_events.csv').open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=['task','phase','seconds']);writer.writeheader();writer.writerows(records)
    if error:raise RuntimeError(error)


if __name__=='__main__':main()

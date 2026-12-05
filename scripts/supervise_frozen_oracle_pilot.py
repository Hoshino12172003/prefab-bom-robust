"""Run the unchanged, authorized pilot engine with first-three stop checks and progress.

No model construction or optimization logic here: all real work delegates to the
SHA-bound engine.WorkerBackend. This file is archived in the execution audit.
"""
from pathlib import Path
import json,sys,threading,time,traceback
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.contract import Context,atomic,load,fingerprint
from scenario_agent.oracle_pilot.engine import WorkerBackend,run_jobs,certify_packet,packet_identity,cell_state
from scenario_agent.diagnostics.intervention_aligned import digest,check


def now():return datetime.now(timezone.utc).isoformat()


def progress(ctx,start,current,peak):
    counts=dict(planned_queries=91,attempted_queries=0,certified_queries=0,uncertified_queries=0,failed_queries=0,
                pending_queries=0,historical_reused_cells=0,cumulative_solver_time=0.0,
                cumulative_wall_clock_time=time.monotonic()-start,peak_observed_process_memory_bytes=peak,
                current_query_identity=current,updated_at_UTC=now(),ML_FITS=0)
    for q in ctx.queries:
        p=ctx.state/'cells'/(q['query_id']+'.json')
        if not p.exists():
            if q['execution_action']=='NEW_EXACT_SOLVE':counts['pending_queries']+=1
            continue
        record=load(p);check(fingerprint(record['result'])==record['result_sha256'],'Progress checkpoint seal mismatch')
        r=record['result']
        if q['cell_status']=='REUSE_CERTIFIED':counts['historical_reused_cells']+=int(r['certificate_valid']);continue
        counts['attempted_queries']+=1
        counts['certified_queries']+=int(r['certificate_valid'])
        counts['uncertified_queries']+=int(not r['certificate_valid'])
        counts['failed_queries']+=int(not r['certificate_valid'] and r.get('status') not in (9,13,17))
        counts['cumulative_solver_time']+=r.get('Runtime') or 0
        counts['peak_observed_process_memory_bytes']=max(counts['peak_observed_process_memory_bytes'],r.get('peak_RSS_bytes') or 0)
    atomic(ctx.state/'progress.json',counts)
    return counts


def main():
    import importlib.metadata,psutil,shutil
    root=Path(__file__).resolve().parents[1];ctx=Context(root);ctx.require_authorized()
    check(not list((ctx.state/'attempts').glob('*/*/intent.json')),'Initial authorized execution already has attempts; review before resuming')
    protected={p for folder in ('docs/scenario_agent_v1/oracle_pilot_protocol','docs/scenario_agent_v1/oracle_pilot_preflight_review',
        'experiments/scenario_agent_v1/data','experiments/scenario_agent_v1/training/v1','src/prefab_v3','src/prefab_v25')
        for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    before={str(p.relative_to(root)):digest(p) for p in sorted(protected)}
    atomic(ctx.state/'protected_source_snapshot.json',before)
    atomic(ctx.state/'execution_authorization_audit.json',dict(protocol_id=ctx.audit['protocol_id'],recorded_at_UTC=now(),
        user_authorized_new_queries=91,first_batch_size=3,automatic_retry_authorized=False,
        explicit_scope='14 policies x 7 RHS; 7 historical reuse; 79 risk + 12 NR; no ML/C&CG/V1 changes',
        authorization=ctx.grant(),supervisor_sha256=digest(Path(__file__))))
    import gurobipy as gp
    environment=dict(python=sys.version,executable=sys.executable,gurobi_distribution=importlib.metadata.version('gurobipy'),
        gurobi_runtime='.'.join(map(str,gp.gurobi.version())),available_RAM_bytes=psutil.virtual_memory().available,
        disk_free_bytes=shutil.disk_usage(ctx.state).free,checked_at_UTC=now(),optimization_calls=0)
    check(environment['gurobi_runtime']=='13.0.1' and environment['available_RAM_bytes']>=8e9 and environment['disk_free_bytes']>=10e9,'Environment preflight failed')
    with gp.Env(empty=True) as env:
        env.setParam('LogToConsole',0);env.setParam('LogFile',str(ctx.state/'license_precheck.log'))
        for key in ('SoftMemLimit','MemLimit'):env.setParam(key,ctx.solver['parameters'][key])
        env.start()
    environment['license_environment_start']='PASS'
    atomic(ctx.state/'environment_check.json',environment)
    start=time.monotonic();stop=threading.Event();current=None;peak=0;monitor_errors=[]
    first=[q for q in ctx.queries if q['execution_action']=='NEW_EXACT_SOLVE'][:3]
    observed=[];backend=WorkerBackend()
    def monitor():
        nonlocal peak
        while not stop.is_set():
            try:
                for child in psutil.Process().children(recursive=True):
                    try:peak=max(peak,child.memory_info().rss)
                    except psutil.NoSuchProcess:pass
                progress(ctx,start,current,peak)
            except Exception as e:monitor_errors.append(str(e));stop.set()
            stop.wait(.5)
    def supervised(c,q,folder):
        nonlocal current
        if monitor_errors:raise SystemExit('Progress monitor failed: '+repr(monitor_errors))
        current={k:q[k] for k in ('query_id','policy_id','scenario_id','effective_rhs_id','model_instance_id')}
        if len(observed)==3 and not (ctx.state/'first_three_acceptance.json').exists():
            witnesses=[cell_state(c,r) for r in first]
            if not all(r['state']=='CERTIFIED' for r in witnesses):raise SystemExit('First batch checkpoint validation failed')
            atomic(ctx.state/'first_three_acceptance.json',dict(status='PASS',query_ids=[r['query_id'] for r in first],checked_at_UTC=now(),
                checks='exact certificate; frozen source/parameters; fixed policy/RHS; complete artifact hashes; retained checkpoints',
                results=[r['result'] for r in witnesses]))
            print('FIRST_THREE_EXACT_CERTIFIED: PASS',flush=True)
        print('START '+q['policy_id']+' '+q['scenario_id'],flush=True)
        try:p=backend(c,q,folder)
        except BaseException as e:raise SystemExit('Execution/resource failure: '+str(e)) from e
        try:
            packet_identity(c,q,p)
            if p['status'] in ('WORKER_EXCEPTION','OUT_OF_MEMORY'):raise ValueError('Worker failure: '+str(p.get('failure_reason')))
            cert=certify_packet(p)
        except Exception as e:
            if len(observed)<3 or p['status'] not in (9,13,17):raise SystemExit('Stop on execution/first-batch certification failure: '+str(e)) from e
            cert=None
        observed.append(q['query_id'])
        print('END '+q['policy_id']+' '+q['scenario_id']+' status='+str(p['status'])+' Q='+str(cert['Q_exact'] if cert else None),flush=True)
        return p
    thread=threading.Thread(target=monitor,daemon=True);thread.start();outcome='RUNNING';error=None
    try:
        result=run_jobs(ctx,supervised)
        outcome='COMPLETE' if result['complete'] else 'PARTIAL'
    except BaseException as e:
        outcome='BLOCKED';error=type(e).__name__+': '+str(e);traceback.print_exc()
    finally:
        stop.set();thread.join(timeout=10);current=None
        p=progress(ctx,start,current,peak)
        check(all(digest(root/rel)==h for rel,h in before.items()),'Protected V1/model/protocol mutation')
        atomic(ctx.state/'supervised_execution_outcome.json',dict(status=outcome,error=error,progress=p,ended_at_UTC=now(),
            protected_files_unchanged=True,ML_FITS=0,FORMAL_CCG_MODIFICATIONS=0,EXISTING_V1_MODIFICATIONS=0,monitor_errors=monitor_errors))
    print(json.dumps(dict(outcome=outcome,progress=p,error=error),ensure_ascii=False),flush=True)
    return 0 if outcome=='COMPLETE' else 3


if __name__=='__main__':raise SystemExit(main())

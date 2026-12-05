"""Authorized continuation; delegates every solve to the SHA-bound repaired runner."""
from pathlib import Path
import sys,time,threading,json,shutil,traceback
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.contract import Context,atomic,load
from scenario_agent.oracle_pilot.engine import run_jobs,WorkerBackend,cell_state,packet_identity,certify_packet,attempts_dir
from scenario_agent.diagnostics.intervention_aligned import digest,check
from scenario_agent.oracle_pilot.native_io import STAGING_ROOT
from supervise_frozen_oracle_pilot import progress

def main():
    import psutil
    root=Path(__file__).resolve().parents[1];c=Context(root);c.verify_review()
    archive=c.state/'continuation_resume_1';archive.mkdir(exist_ok=False)
    # Preserve the prior manifest's mutable files before authorization/progress advance.
    saved=[]
    for name in ('progress.json','authorization_current.json'):
        p=c.state/name;shutil.copyfile(p,archive/name);saved.append(dict(original=str(p.relative_to(root)),snapshot=str((archive/name).relative_to(root)),sha256=digest(p)))
    existing={q['query_id']:digest(c.state/'cells'/(q['query_id']+'.json')) for q in c.queries if cell_state(c,q)['state']=='CERTIFIED'}
    pending=[q for q in c.queries if q['execution_action']=='NEW_EXACT_SOLVE' and cell_state(c,q)['state'] in ('PENDING','RECOVERABLE_CERTIFIED_RESULT')]
    check(len(existing)==18 and len(pending)==80,'Recovery checkpoint scope differs from interrupted continuation')
    check(all(len(list(attempts_dir(c,q).glob('*/intent.json')))<=1 for q in pending),'Implicit retries forbidden')
    c._authorization(dict(execution_authorized=True,binding=c.binding,attempt_limits={q['query_id']:1 for q in pending},
        explicit_operator_confirmation=c.audit['protocol_id'],explicit_scope='User authorized remaining 88 only; preserve certified 10; no retries or ML',query_limit=88))
    atomic(archive/'authorization_scope.json',dict(authorization=c.grant(),preserved_certified_checkpoint_sha256=existing,
        prior_mutable_snapshots=saved,supervisor_sha256=digest(Path(__file__))))
    start=time.monotonic();stop=threading.Event();current=None;peak=0;errors=[];calls=[];backend=WorkerBackend()
    def monitor():
        nonlocal peak
        while not stop.is_set():
            try:
                for child in psutil.Process().children(recursive=True):
                    try:peak=max(peak,child.memory_info().rss)
                    except psutil.NoSuchProcess:pass
                p=progress(c,start,current,peak);p['continuation_attempted_queries']=len(calls);atomic(archive/'progress.json',p)
            except Exception as e:errors.append(str(e));stop.set()
            stop.wait(1)
    def supervised(ctx,q,folder):
        nonlocal current
        if errors:raise SystemExit('Progress infrastructure failure: '+repr(errors))
        current={k:q[k] for k in ('query_id','policy_id','scenario_id','effective_rhs_id')};calls.append(q['query_id'])
        print('START '+str(len(calls))+'/88 '+q['policy_id']+' '+q['scenario_id'],flush=True)
        started=time.monotonic()
        try:
            try:p=backend(ctx,q,folder)
            except psutil.NoSuchProcess as e:
                # A worker can exit between poll() and memory_info(). Accept ONLY an already exact durable packet.
                p=load(folder/'packet.json');packet_identity(ctx,q,p);certify_packet(p)
                p['wall_seconds']=time.monotonic()-started;p['peak_RSS_bytes']=None
                atomic(folder/'monitor_exit_recovery.json',dict(error=str(e),worker_already_exited=True,durable_packet_exactly_verified=True,additional_solver_calls=0))
        except BaseException as e:raise SystemExit('System/resource failure: '+str(e)) from e
        try:
            packet_identity(ctx,q,p)
            if p['status'] not in (2,9,13,17):raise ValueError('System/solver exception: '+str(p.get('failure_reason',p['status'])))
            cert=certify_packet(p)
        except Exception as e:
            if p['status'] not in (9,13,17):raise SystemExit('Identity/certification failure: '+str(e)) from e
            cert=None
        print('END '+str(len(calls))+'/88 '+q['policy_id']+' '+q['scenario_id']+' Q='+str(cert['Q_exact'] if cert else None),flush=True)
        return p
    t=threading.Thread(target=monitor,daemon=True);t.start();error=None;state='BLOCKED'
    try:
        result=run_jobs(c,supervised);state='COMPLETE' if result['complete'] else 'PARTIAL'
    except BaseException as e:error=repr(e);traceback.print_exc()
    finally:
        stop.set();t.join(timeout=10);current=None;final=progress(c,start,current,peak);c.revoke()
        check(all(digest(c.state/'cells'/(key+'.json'))==h for key,h in existing.items()),'Certified checkpoint changed')
        atomic(archive/'execution_outcome.json',dict(status=state,error=error,calls=calls,progress=final,
            preserved_certified_10=True,execution_authorized=False,remaining_staging_files=[str(p) for p in STAGING_ROOT.iterdir()],
            ML_FITS=0,FORMAL_CCG_MODIFICATIONS=0,EXISTING_V1_MODIFICATIONS=0))
    print(json.dumps(dict(status=state,error=error,progress=final)),flush=True)

if __name__=='__main__':main()

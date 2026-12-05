"""Execute exactly the three reauthorized frozen queries through the reviewed worker."""
from pathlib import Path
import json,sys,threading,time,traceback
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.contract import Context,atomic,load
from scenario_agent.oracle_pilot.engine import run_jobs,WorkerBackend,packet_identity,certify_packet,cell_state
from scenario_agent.oracle_pilot.native_io import STAGING_ROOT
from scenario_agent.diagnostics.intervention_aligned import check,digest
# Reuse the existing, solver-free progress reporter; no second solve implementation.
from supervise_frozen_oracle_pilot import progress


def main():
    import psutil
    root=Path(__file__).resolve().parents[1];ctx=Context(root);grant=ctx.require_authorized()
    first=[q for q in ctx.queries if q['execution_action']=='NEW_EXACT_SOLVE'][:3]
    check(set(grant['attempt_limits'])=={q['query_id'] for q in first},'This entry requires exactly the first-three authorization')
    check(not list((ctx.state/'attempts').glob('*/*/optimization_started.json')),'Existing optimization evidence requires resume review, not an automatic retry')
    originals=load(ctx.review/'protected_files_before_repair.json')
    check(all(digest(root/p)==h for p,h in originals.items()),'Original evidence/source changed')
    atomic(ctx.state/'first_three_execution_scope.json',dict(user_authorized_queries=[q['query_id'] for q in first],
        authorization_id=grant['authorization_id'],parent_failed_attempt='oracle_pilot_v11: K215_C/NR before optimize',
        independent_experimental_sample_count_not_increased_by_retry=True,remaining_88_authorized=False))
    backend=WorkerBackend();start=time.monotonic();stop=threading.Event();current=None;peak=0;monitor_errors=[];calls=[]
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
        check(not monitor_errors,'Progress monitor failed')
        current={k:q[k] for k in ('query_id','policy_id','scenario_id','effective_rhs_id')}
        calls.append(q['query_id']);print('START '+q['policy_id']+' '+q['scenario_id'],flush=True)
        try:
            packet=backend(c,q,folder);packet_identity(c,q,packet);cert=certify_packet(packet)
        except BaseException as e:raise SystemExit('FIRST_THREE_STOP: '+str(e)) from e
        print('EXACT '+q['policy_id']+' '+q['scenario_id']+' Q='+str(cert['Q_exact']),flush=True)
        return packet
    thread=threading.Thread(target=monitor,daemon=True);thread.start();error=None;accepted=[]
    try:
        run_jobs(ctx,supervised)
        for q in first:
            state=cell_state(ctx,q);check(state['state']=='CERTIFIED','First-three checkpoint missing certification');accepted.append(state['result'])
        check(calls==[q['query_id'] for q in first],'Manifest order/call count changed')
        check(not list(STAGING_ROOT.iterdir()),'Staging files retained: inspect infrastructure before continuing')
        status='PASS'
    except BaseException as e:
        status='BLOCKED';error=type(e).__name__+': '+str(e);traceback.print_exc()
    finally:
        stop.set();thread.join(timeout=10);current=None
        final=progress(ctx,start,current,peak);ctx.revoke()
        check(all(digest(root/p)==h for p,h in originals.items()),'Protected original file changed')
        atomic(ctx.state/'first_three_execution_audit.json',dict(status=status,error=error,authorized_query_count=3,
            attempted_queries=calls,optimize_calls=len(list((ctx.state/'attempts').glob('*/*/optimization_started.json'))),
            accepted_results=accepted,progress=final,execution_authorized=False,
            temporary_files_remaining=[str(p) for p in STAGING_ROOT.iterdir()],
            Gurobi_worker_environment_initializations=len(list((ctx.state/'attempts').glob('*/*/native_io_intent.json'))),
            protected_original_files_unchanged=True,ML_FITS=0,FORMAL_CCG_MODIFICATIONS=0,EXISTING_V1_MODIFICATIONS=0))
    print(json.dumps(dict(status=status,error=error,progress=final),ensure_ascii=False),flush=True)
    return 0 if status=='PASS' else 3


if __name__=='__main__':raise SystemExit(main())

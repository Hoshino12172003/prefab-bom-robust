"""Monitor the actual reviewed CLI resume command; no substitute solver implementation."""
from pathlib import Path
import json,sys,time,subprocess,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.contract import Context,atomic,load,fingerprint
from scenario_agent.oracle_pilot.engine import cell_state
from scenario_agent.diagnostics.intervention_aligned import check,digest
from supervise_frozen_oracle_pilot import progress

def main():
    import psutil
    c=Context(Path(__file__).resolve().parents[1]);grant=c.require_authorized()
    check(len(grant['attempt_limits'])==37,'Authorization must cover exactly remaining 37')
    out=c.state/'completion37';out.mkdir(exist_ok=False)
    existing={q['query_id']:digest(c.state/'cells'/(q['query_id']+'.json')) for q in c.queries if cell_state(c,q)['state']=='CERTIFIED'}
    check(len(existing)==61,'Expected existing certified 61')
    for name in ('progress.json','authorization_current.json'):shutil.copyfile(c.state/name,out/('previous_'+name))
    atomic(out/'scope.json',dict(grant=grant,preserved61=existing,supervisor_sha256=digest(Path(__file__)),additional_attempt_budget_authorized=False))
    command=[sys.executable,str(c.root/'scripts/run_scenario_agent_oracle_pilot.py'),'resume']
    start=time.monotonic();peak=0;error=None;events=[];current=None
    try:
        for dispatch in range(2):
            with (out/f'resume_{dispatch+1}_stdout.log').open('wb') as stream:
                child=subprocess.Popen(command,cwd=c.root,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
                while child.poll() is None:
                    active=[]
                    for process in psutil.Process(child.pid).children(recursive=True):
                        try:
                            peak=max(peak,process.memory_info().rss)
                            args=process.cmdline()
                            if '--query-id' in args:active.append(args[args.index('--query-id')+1])
                        except psutil.NoSuchProcess:pass
                    current=active[0] if active else None
                    p=progress(c,start,current,peak);p['authorized_remaining_scope']=37;atomic(out/'progress.json',p)
                    for q in c.queries:
                        if q['query_id'] not in grant['attempt_limits']:continue
                        path=c.state/'cells'/(q['query_id']+'.json')
                        if not path.exists():continue
                        r=load(path)['result']
                        if not r['certificate_valid'] and r['query_signature']!=load(c.review/'checkpoint_registry.json').get(q['query_id'],{}).get('query_signature'):
                            s=cell_state(c,q)
                            if s['state']=='RECOVERABLE_CERTIFIED_RESULT':continue
                            if r.get('packet',{}).get('status') in (9,13,17):continue
                            error='Persistent infrastructure/identity failure: '+q['query_id']+' '+str(r.get('failure_reason'))
                            c.revoke();events.append(error)
                    time.sleep(1)
                code=child.wait()
            atomic(out/f'command_{dispatch+1}.json',dict(command=command,returncode=code))
            if error:break
            recoverable=[q['query_id'] for q in c.queries if cell_state(c,q)['state']=='RECOVERABLE_CERTIFIED_RESULT']
            if not recoverable:break
            events.append(dict(recover_existing_exact_packets=recoverable,additional_optimization_budget=0))
    except BaseException as e:
        error=repr(e)
        c.revoke()
        if 'child' in locals():
            try:child.wait(timeout=20)
            except subprocess.TimeoutExpired:child.terminate();child.wait()
    finally:
        c.revoke();current=None;final=progress(c,start,current,peak)
        check(all(digest(c.state/'cells'/(key+'.json'))==h for key,h in existing.items()),'Previously certified checkpoint modified')
        states={q['query_id']:cell_state(c,q)['state'] for q in c.queries}
        atomic(out/'execution_outcome.json',dict(status='COMPLETE' if all(s=='CERTIFIED' for s in states.values()) else 'BLOCKED' if error else 'PARTIAL',
            error=error,events=events,states=states,progress=final,preserved61=True,execution_authorized=False,
            ML_FITS=0,FORMAL_CCG_MODIFICATIONS=0,EXISTING_V1_MODIFICATIONS=0))
    print(json.dumps(dict(error=error,progress=final),ensure_ascii=False),flush=True)

if __name__=='__main__':main()

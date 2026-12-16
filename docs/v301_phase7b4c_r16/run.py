"""One-shot r16 gate. No general instance or retry option."""
import json, os, subprocess, sys
from pathlib import Path
from prefab_v301.direct_preflight import normalized
import gurobipy as gp
from prefab_v301.benchmark_c import load
from prefab_v301.lccg import requests
from prefab_v301.direct_preflight import semantic_hash

out = Path(__file__).resolve().parent
base = 'ea735ce0ea82dcd70c58244c04b3c1661f67a404'
limits = {'D':3,'G':183,'G+D':164,'G+D+R':164,'G+D+R+J':164}
params = dict(Threads=1,TimeLimit=30,Seed=0,MIPGap=0,MIPGapAbs=0,IntFeasTol=1e-9,
              FeasibilityTol=1e-8,SoftMemLimit=1,MemLimit=2,DualReductions=0)
data = load('C-S-01',16)
identity = data.identity()


def check(ok):
    if not ok:
        raise ValueError('r16 gate mismatch')


def git(*args):
    return subprocess.check_output(['git',*args],text=True).strip()


def run():
    check(identity=='85aa7916ec416c1daa349fb2688afb33c64b29a7d4f9591b347eaca5e722de07')
    check(git('rev-parse','HEAD^')==base and not git('status','--porcelain'))
    check(git('diff','--name-only',base,'HEAD')=='docs/v301_phase7b4c_r16/run.py')
    slot = Path(git('rev-parse','--git-common-dir'))/'v301-7b4c-r16-once'
    slot.mkdir()
    folder = out/'run'
    folder.mkdir()
    calls = 0
    passed = False
    reference = None
    with (folder/'ledger.jsonl').open('x') as log:
        def save(**row):
            log.write(json.dumps(row)+'\n')
            log.flush()
            os.fsync(log.fileno())
        save(commit=git('rev-parse','HEAD'),input=identity,params=params,limits=limits,
             version=gp.gurobi.version(),scope='Phase 7B-4C r16 only')
        try:
            for method,limit in limits.items():
                events = []
                def emit(e):
                    check(e['parent']==(events[-1]['digest'] if events else None))
                    check(e['digest']==semantic_hash({k:v for k,v in e.items() if k!='digest'}))
                    if e['event']=='lock':
                        check(len(e['traces'])==16)
                        if reference is not None:
                            check(e['locks']==reference[:len(e['locks'])])
                    events.append(e)
                    save(method=method,event=e)
                with gp.Env(empty=True) as env:
                    env.setParam('LogToConsole',0)
                    env.start()
                    gen = requests(data,method,env,emit)
                    n = 0
                    pending = None
                    while True:
                        try:
                            m = next(gen)
                        except StopIteration as end:
                            check(end.value is not None and len(end.value)==3)
                            if method=='D':
                                reference = normalized(end.value)
                            check(normalized(end.value)==reference)
                            m = None
                        if pending:
                            r = events[pending]
                            task = events[pending-1]['task']
                            check(r['event']=='response' and (r['status']==2 or
                                  (task['fixed'] is not None and r['status']==3)))
                            save(certified=calls,status=r['status'],seconds=r['runtime'])
                        if m is None:
                            save(method=method,completed=n,levels=reference)
                            break
                        check(n<limit and calls<678 and events[-1]['event']=='request')
                        for k,v in params.items():
                            m.setParam(k,v)
                        check(all(getattr(m.Params,k)==v for k,v in params.items()))
                        calls += 1
                        n += 1
                        pending = len(events)
                        save(debit=calls,method=method,request=events[-1]['digest'])
                        lines = []
                        def callback(model,where):
                            if where==gp.GRB.Callback.MESSAGE:
                                lines.append(model.cbGet(gp.GRB.Callback.MSG_STRING))
                        try:
                            m.optimize(callback)
                        finally:
                            (folder/f'{calls:02}.log').write_text(''.join(lines),encoding='utf8')
                        check(lines)
            passed = True
        finally:
            save(closed=True,execution_authorized=False,calls=calls,passed=passed)
            print('closed',calls,passed)


if __name__=='__main__' and sys.argv[1:]==['--r16-once']:
    run()

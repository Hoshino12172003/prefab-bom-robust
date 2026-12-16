"""One-shot mini gate. No general instance or retry option."""
import json, os, subprocess, sys
from pathlib import Path
from itertools import product
import gurobipy as gp
from test_v301_phase7b4 import example
from prefab_v301.lccg import requests
from prefab_v301.direct_preflight import semantic_hash

out = Path(__file__).resolve().parent
base = 'ec7b9054ca4b0039654ff3f468dc4cde58ff48ec'
limits = {'D':3,'G':14,'G+D':8,'G+D+R':8,'G+D+R+J':8}
params = dict(Threads=1,TimeLimit=30,Seed=0,MIPGap=0,MIPGapAbs=0,IntFeasTol=1e-9,
              FeasibilityTol=1e-8,SoftMemLimit=1,MemLimit=2,DualReductions=0)
data = example()
identity = data.identity()


def check(ok):
    if not ok:
        raise ValueError('mini gate mismatch')


def outcomes(s):
    # Available upon purchase, zero assembly lead, uncongested three-car line.
    return {(sum(v<=d for v,d in zip(days,(0,2,2))),
             sum(max(0,v-d) for v,d in zip(days,(0,2,2))))
            for days in product(range(5),repeat=3)
            if all(sum(n for n,v in zip((2,1,1),days) if v<=t)<=sum(s[:t+1])
                   for t in range(4))}


scores = {w:outcomes(s) for w,s in dict(u=[3,0,0,0],v=[2,0,0,2],nom=[4,0,0,2]).items()}


def expected(task):
    if task['fixed'] is not None:
        check(task['fixed']==[])
        z,b = task['target']
        return max((a for a,d in scores[task['tracks'][0]] if a>=z and d<=b),default=None)
    locks = task['locks']
    check(locks==[2,3][:len(locks)])
    points = [(-min(a for a,d in path),max(d for a,d in path),0)
              for path in product(*(scores[w] for w in task['tracks']))]
    value = min(points)[len(locks)]
    return -value if not locks else value


def git(*args):
    return subprocess.check_output(['git',*args],text=True).strip()


def run():
    check(identity=='aab8ba5b6c401bb7d08f32b1aadaf5b561329454bf0c801d94595b701922ab56')
    check(git('rev-parse','HEAD^')==base and not git('status','--porcelain'))
    check(git('diff','--name-only',base,'HEAD')=='docs/v301_phase7b4c/run.py')
    slot = Path(git('rev-parse','--git-common-dir'))/'v301-7b4c-mini-once'
    slot.mkdir()
    folder = out/'run'
    folder.mkdir()
    calls = 0
    passed = False
    with (folder/'ledger.jsonl').open('x') as log:
        def save(**row):
            log.write(json.dumps(row)+'\n')
            log.flush()
            os.fsync(log.fileno())
        save(commit=git('rev-parse','HEAD'),input=identity,params=params,limits=limits,
             version=gp.gurobi.version(),scope='Phase 7B-4C mini only')
        try:
            for method,limit in limits.items():
                events = []
                def emit(e):
                    check(e['parent']==(events[-1]['digest'] if events else None))
                    check(e['digest']==semantic_hash({k:v for k,v in e.items() if k!='digest'}))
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
                            check(end.value==(2,3,0))
                            m = None
                        if pending:
                            r = events[pending]
                            answer = expected(events[pending-1]['task'])
                            check(r['event']=='response' and ((answer is None and r['status']==3)
                                  or (answer is not None and r['status']==2 and abs(r['objective']-answer)<=1e-8)))
                            save(certified=calls,independent=answer,status=r['status'],seconds=r['runtime'])
                        if m is None:
                            save(method=method,completed=n,levels=[2,3,0])
                            break
                        check(n<limit and calls<41 and events[-1]['event']=='request')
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


if __name__=='__main__' and sys.argv[1:]==['--mini-once']:
    run()

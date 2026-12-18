"""Local Dataset C scalability pilot. No execution without --run."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import psutil

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src'))
from prefab_v301.benchmark_c import load
from prefab_v301.direct_preflight import normalized, semantic_hash
from prefab_v301.lccg import representatives
from online import METHODS, requests

BASE = '06b305b6132bb447c0e06612b7f69fadb77e12e4'
PARAMS = dict(Threads=1, TimeLimit=300, Seed=0, MIPGap=0, MIPGapAbs=0,
              IntFeasTol=1e-9, FeasibilityTol=1e-8, SoftMemLimit=1,
              MemLimit=2, DualReductions=0)
GIB = 1024**3


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def plan(n):
    data = load('C-S-01', n)
    with (ROOT/'docs/v301_phase7b2/instances.csv').open() as f:
        row, = [r for r in csv.DictReader(f) if r['id']==f'C-S-01-R{n}']
    frontier = len(set(representatives(data.inst).values()))
    check(data.identity()==row['input_sha256'] and frontier==int(row['frontier']), 'input drift')
    limits = {}
    for method in METHODS:
        r = (frontier if '+D' in method and not method.endswith('+U') else n)-1
        limits[method] = 3 if method.startswith('D') else 3+4*r+r*(r+1)//2
    return data, row, limits


def run(data, method, folder, limit, reference):
    import gurobipy as gp
    start = time.perf_counter()
    deadline = start+3600
    count = cuts = masters = 0
    seconds = 0.
    parent = task = None
    state = 'FAILED'
    with (folder/'events.jsonl').open('x') as f:
        def save(**row):
            f.write(json.dumps(row)+'\n')
            f.flush()
            os.fsync(f.fileno())

        def emit(e):
            nonlocal parent, task, cuts
            check(e['parent']==parent and semantic_hash({k:v for k,v in e.items() if k!='digest'})==e['digest'], 'chain')
            parent = e['digest']
            save(event=e)
            if e['event']=='screen':
                print('certified tracks',len(e['witnesses']),flush=True)
            if e['event']=='request':
                task = e['task']
            elif e['event']=='cut':
                cuts += 1
            elif e['event']=='lock':
                check(set(e['traces'])==set(data.inst.scenarios), 'panel')
                check(reference is None or reference[:len(e['locks'])]==e['locks'], 'level mismatch')

        try:
            with gp.Env(empty=True) as env:
                env.setParam('LogToConsole',0)
                env.start()
                gen = requests(data,method,env,emit)
                while True:
                    try:
                        model = next(gen)
                    except StopIteration as end:
                        result = normalized(end.value)
                        check(result is not None and len(result)==3, 'incomplete')
                        check(reference is None or result==reference,'objective mismatch')
                        state = 'CERTIFIED'
                        break
                    remaining = deadline-time.perf_counter()
                    if remaining<=0:
                        state = 'METHOD_LIMIT'
                        gen.close()
                        break
                    check(count<limit,'call cap')
                    for k,v in PARAMS.items():
                        model.setParam(k,v)
                    model.Params.TimeLimit = min(remaining, PARAMS['TimeLimit'])
                    count += 1
                    masters += int(task['fixed'] is None)
                    print(method,count,'L',len(task['locks'])+1,'tracks',len(task['tracks']),flush=True)
                    lines = []
                    def callback(m, where):
                        if where==gp.GRB.Callback.MESSAGE:
                            lines.append(m.cbGet(gp.GRB.Callback.MSG_STRING))
                    save(debit=count,request=parent,time_limit=model.Params.TimeLimit)
                    try:
                        model.optimize(callback)
                    finally:
                        (folder/f'{count:04}.log').write_text(''.join(lines),encoding='utf8')
                    check(lines,'missing native log')
                    seconds += model.Runtime
                    save(status=model.Status,seconds=model.Runtime,fingerprint=model.Fingerprint)
                    if model.Status in (gp.GRB.TIME_LIMIT,gp.GRB.MEM_LIMIT):
                        state = 'TIME_LIMIT' if model.Status==gp.GRB.TIME_LIMIT else 'MEM_LIMIT'
                        gen.close()
                        break
        finally:
            summary = dict(method=method,status=state,calls=count,masters=masters,cuts=cuts,
                           solver_s=seconds,wall_s=time.perf_counter()-start,
                           levels=result if state=='CERTIFIED' else None)
            save(closed=True,**summary)
            (folder/'result.json').write_text(json.dumps(summary))
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('n',type=int,choices=[32,64,128])
    parser.add_argument('--run',action='store_true')
    args = parser.parse_args()
    os.chdir(ROOT)
    data,row,limits = plan(args.n)
    paths = ['src/prefab_v301','experiments/configs/v301_phase7b2','docs/v301_phase7b2/instances.csv','docs/v301_phase7b5b2']
    check(not git('diff','--name-only',BASE,'--',*paths),'baseline changes')
    manifest = dict(instance=row,limits=limits,params=PARAMS,method_seconds=3600,
                    online=hashlib.sha256(Path(__file__).with_name('online.py').read_bytes()).hexdigest(),head=git('rev-parse','HEAD'),runner=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    print(json.dumps(manifest,indent=2))
    if not args.run:
        return
    check(not git('status','--porcelain','--',*paths,'docs/v301_phase7b5b3'),'dirty inputs')
    import gurobipy as gp
    manifest['gurobi'] = gp.gurobi.version()
    check(manifest['gurobi']==(13,0,1),'use R16 solver version')
    folder = ROOT.parent/'v301-7b5b3-local'/row['id']
    check(not folder.exists(),'existing run, do not overwrite')
    check(psutil.virtual_memory().available>=12*GIB,'need 12 GiB free')
    folder.mkdir(parents=True)
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2))
    reference = None
    with (folder/'summary.csv').open('x',newline='') as f:
        writer = csv.writer(f)
        writer.writerow('method status calls masters cuts solver_s wall_s levels peak_MiB'.split())
        for method,limit in limits.items():
            dest = folder/method
            dest.mkdir()
            proc = subprocess.Popen([sys.executable,'-B',__file__,'--run-worker',str(args.n),method,str(dest),json.dumps(reference)])
            peak = 0
            try:
                child = psutil.Process(proc.pid)
                while proc.poll() is None:
                    try:
                        mem = child.memory_info()
                    except psutil.NoSuchProcess:
                        break
                    peak = max(peak,getattr(mem,'peak_wset',mem.rss))
                    check(peak<12*GIB and psutil.virtual_memory().available>4*GIB,'memory guard, batch stopped')
                    time.sleep(.2)
                check(proc.wait()==0,'worker failed, inspect logs')
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
            result = json.loads((dest/'result.json').read_text())
            writer.writerow([*result.values(),round(peak/2**20,1)])
            f.flush()
            print(result,flush=True)
            if result['status']=='CERTIFIED' and reference is None:
                reference = result['levels']
    complete = all(json.loads((folder/m/'result.json').read_text())['status']=='CERTIFIED'
                   for m in METHODS)
    print('MATCH' if complete else 'INCOMPLETE',folder)
    if not complete:
        raise SystemExit(2)


if __name__=='__main__':
    if sys.argv[1:2]==['--run-worker']:
        _,_,n,method,path,ref = sys.argv
        data,row,limits = plan(int(n))
        dest = Path(path)
        check(dest==ROOT.parent/'v301-7b5b3-local'/row['id']/method,'worker path')
        check(json.loads((dest.parent/'manifest.json').read_text())['instance']==row,'manifest')
        check(not (dest/'events.jsonl').exists(),'duplicate worker')
        run(data,method,dest,limits[method],json.loads(ref))
    else:
        main()

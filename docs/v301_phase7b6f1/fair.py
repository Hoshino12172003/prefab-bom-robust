"""U14 resource comparison only. No optimization without --run-full."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from hashlib import sha256

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v301_phase7b6e'))
from run_full import (ROOT, LIMIT, requests, full, local, require, psutil,
                      normalized, semantic_hash, manifest as baseline_manifest)

OUT = ROOT.parent/'v301-7b6f1-u14-full'
SECONDS = 10800
PARAMS = dict(local.PARAMS, TimeLimit=SECONDS, SoftMemLimit=8, MemLimit=12)
check = require


def manifest(data):
    return dict(baseline_manifest(data),params=PARAMS,seconds_per_arm=SECONDS,
                process_limit_GiB=16,system_reserve_GiB=6,minimum_available_GiB=14)


def run(data, method, folder, limit, reference):
    import gurobipy as gp
    start = time.perf_counter()
    deadline = start+SECONDS
    count = cuts = masters = 0
    seconds = 0.
    parent = task = None
    locks = []
    peak_gb = 0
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
                locks[:] = e['locks']
                check(set(e['traces'])==set(data.inst.scenarios), 'panel')
                check(reference is None or reference[:len(e['locks'])]==e['locks'], 'level mismatch')

        try:
            with gp.Env(empty=True) as env:
                env.setParam('LogToConsole',0)
                for key,value in PARAMS.items():
                    env.setParam(key,value)
                env.start()
                gen = requests(data,method,env,emit)
                while True:
                    try:
                        model = next(gen)
                    except StopIteration as end:
                        result = normalized(end.value)
                        check(result is not None and len(result)==3, 'incomplete')
                        check(reference is None or result==reference,'objective mismatch')
                        state = 'CERTIFIED' if time.perf_counter() <= deadline else 'METHOD_LIMIT'
                        break
                    remaining = deadline-time.perf_counter()
                    if remaining<=0:
                        state = 'METHOD_LIMIT'
                        gen.close()
                        break
                    check(count<limit,'call cap')
                    for k,v in PARAMS.items():
                        model.setParam(k,v)
                    model.Params.TimeLimit = remaining
                    count += 1
                    masters += int(task['fixed'] is None)
                    print(method,count,'L',len(task['locks'])+1,'tracks',len(task['tracks']),flush=True)
                    log_path = folder/f'{count:04}.log'
                    def callback(m, where):
                        if where==gp.GRB.Callback.MESSAGE:
                            log.write(m.cbGet(gp.GRB.Callback.MSG_STRING))
                    save(debit=count,request=parent,time_limit=model.Params.TimeLimit)
                    with log_path.open('x', encoding='utf8', buffering=1) as log:
                        model.optimize(callback)
                    check(log_path.stat().st_size,'missing native log')
                    seconds += model.Runtime
                    peak_gb = max(peak_gb, model.MaxMemUsed)
                    metrics = dict(status=model.Status,seconds=model.Runtime,fingerprint=model.Fingerprint,
                                   solver_peak_GB=peak_gb,solutions=model.SolCount)
                    for attr in ('ObjVal','ObjBoundC','MIPGap'):
                        try:
                            value = getattr(model,attr)
                            if abs(value)<gp.GRB.INFINITY:
                                metrics[attr] = value
                        except (AttributeError,gp.GurobiError):
                            pass
                    save(**metrics)
                    if model.Status in (gp.GRB.TIME_LIMIT,gp.GRB.MEM_LIMIT):
                        state = 'TIME_LIMIT' if model.Status==gp.GRB.TIME_LIMIT else 'MEM_LIMIT'
                        gen.close()
                        break
        finally:
            summary = dict(method=method,status=state,calls=count,masters=masters,cuts=cuts,
                           solver_s=seconds,locks=locks,solver_peak_GB=peak_gb,wall_s=time.perf_counter()-start,
                           levels=result if state=='CERTIFIED' else None)
            save(closed=True,**summary)
            (folder/'result.json').write_text(json.dumps(summary))
    return summary


def main():
    p = argparse.ArgumentParser()
    flags = p.add_mutually_exclusive_group()
    flags.add_argument('--run-full', action='store_true')
    flags.add_argument('--worker',choices=LIMIT,help=argparse.SUPPRESS)
    args = p.parse_args()
    data = full()
    meta = manifest(data)
    if args.worker:
        require(os.getenv('U14_FAIR_SESSION')==meta['head'] and OUT.is_dir(),'use --run-full')
        method = args.worker
        require(json.loads((OUT/'manifest.json').read_text())==meta,'identity')
        folder = OUT/method
        folder.mkdir()
        result = run(data,method,folder,LIMIT[method],None)
        print(result,flush=True)
        return
    print(meta,flush=True)
    print('Available GiB',round(psutil.virtual_memory().available/local.GIB,2),'output',OUT,flush=True)
    if not args.run_full:
        return
    require(psutil.virtual_memory().available>=14*local.GIB,'need 14 GiB available')
    OUT.mkdir(exist_ok=False)
    (OUT/'manifest.json').write_text(json.dumps(meta,indent=2))
    ref = None
    with (OUT/'summary.jsonl').open('x') as f:
        for method in LIMIT:
            require(psutil.virtual_memory().available>=14*local.GIB,'need 14 GiB before each method')
            print('U14 Full',method,flush=True)
            proc = subprocess.Popen([sys.executable,'-B',__file__,'--worker',method],
                                    env=dict(os.environ,U14_FAIR_SESSION=meta['head'],PYTHONHASHSEED='0'))
            peak = 0
            try:
                child = psutil.Process(proc.pid)
                while proc.poll() is None:
                    try:
                        info = child.memory_info()
                    except psutil.NoSuchProcess:
                        break
                    peak = max(peak,getattr(info,'peak_wset',info.rss))
                    require(peak<16*local.GIB and psutil.virtual_memory().available>6*local.GIB,'memory stop')
                    time.sleep(.2)
                require(proc.wait()==0,'worker failed')
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
            folder = OUT/method
            result = json.loads((folder/'result.json').read_text())
            result['peak_MiB'] = round(peak/2**20,2)
            result['events_sha256'] = sha256((folder/'events.jsonl').read_bytes()).hexdigest()
            f.write(json.dumps(result)+'\n')
            f.flush()
            os.fsync(f.fileno())
            require(result['status'] in ('CERTIFIED','MEM_LIMIT','TIME_LIMIT','METHOD_LIMIT'),'unknown')
            print(method,result['status'],result['levels'],'peak MiB',result['peak_MiB'],flush=True)
            if result['status']=='CERTIFIED':
                if ref is None:
                    ref = result['levels']
                require(result['levels']==ref,'different lexicographic optima')

if __name__=='__main__':
    main()

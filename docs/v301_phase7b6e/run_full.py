"""Explicit local Full U14 execution. No calls without --run-full."""
import argparse
import json
import os
import gc
import subprocess
import time
from dataclasses import replace

from full import (ROOT, FROZEN, full, build, snapshot, adaptive, lccg, local,
                  require, psutil, gp, sys, Path, sha256)
from prefab_v301.direct_preflight import normalized, semantic_hash
from prefab_v301.verification import joint_objectives

OUT = ROOT.parent/'v301-7b6e-u14-full'
LIMIT = {'BOM':14,'D3':3,'G':48,'D':3}

def decode(rows):
    return {tuple(k):n for k,n in rows}

def replay_lock(i,row,mapping):
    responses = {w:tuple(map(decode,row['responses'][j])) for w,j in mapping.items()}
    scores,traces = joint_objectives(i,decode(row['prep']),responses)
    require(tuple(row['locks'])==scores[:len(row['locks'])],'seven-track lock mismatch')
    row['traces'] = {w:(v.on_time,v.backlog_vehicle_days) for w,v in traces.items()}
    row['full_mapping'] = mapping

def engine(data,method,log):
    if method=='BOM':
        return adaptive(data,log)
    if method=='D3':
        reps = set(lccg.representatives(data.inst).values())
        data = replace(data,inst=replace(data.inst,scenarios={
            w:s for w,s in data.inst.scenarios.items() if w in reps}))
        method = 'D'
    return lccg.progress(data,method,log)

def requests(data,method,env,emit):
    root = data.identity()
    mapping = (lccg.representatives(data.inst) if method in ('BOM','D3')
               else {w:w for w in data.inst.scenarios})
    parent = None
    def log(row):
        nonlocal parent
        if row['event']=='lock':
            replay_lock(data.inst,row,mapping)
        body = normalized(dict(row,parent=parent))
        parent = semantic_hash(body)
        emit(dict(body,digest=parent))
    log(dict(event='full',method=method,root=root,mapping=mapping))
    gen = engine(data,method,log)
    q = next(gen)
    while True:
        d = build(data,q,env)
        try:
            m = d.model
            snap = snapshot(d)
            log(dict(event='request',task=q,input=d.identity,matrix=snap[3],
                     variables=m.NumVars,rows=m.NumConstrs,nnz=m.NumNZs))
            require(m.Status==gp.GRB.LOADED,'native status')
            yield m
            require(snapshot(d)[3]==snap[3] and data.identity()==root,'matrix drift')
            ans = lccg.accept(d,snap,q)
            require(ans is not None or q.fixed is not None,'unexpected master infeasibility')
            log(dict(event='response',status=m.Status,fingerprint=m.Fingerprint,
                     gap=m.MIPGap if ans else None,objective=m.ObjVal if ans else None,
                     bound=m.ObjBound if ans else None,raw_bound=m.ObjBoundC if ans else None,
                     residuals=[m.IntVio,m.ConstrVio,m.BoundVio] if ans else None,
                     nonzero=[[j,round(x)] for j,x in enumerate(m.getAttr('X')) if x] if ans else None))
            del snap
        finally:
            d.model.dispose()
            del d,m
            gc.collect()
        try:
            q = gen.send((ans,parent) if method=='BOM' else ans)
        except StopIteration as end:
            return end.value

def manifest(data):
    require(not local.git('status','--porcelain') and gp.gurobi.version()==(13,0,1),'checkout/version')
    return dict(head=local.git('rev-parse','HEAD'),input=data.identity(),limits=LIMIT,
                order=list(LIMIT),params=local.PARAMS,seconds_per_arm=3600,
                gurobi=list(gp.gurobi.version()),mapping=FROZEN['Full']['mapping'])

def main():
    p = argparse.ArgumentParser()
    flags = p.add_mutually_exclusive_group()
    flags.add_argument('--run-full', action='store_true')
    flags.add_argument('--worker',choices=LIMIT,help=argparse.SUPPRESS)
    args = p.parse_args()
    data = full()
    meta = manifest(data)
    if args.worker:
        require(os.getenv('U14_FULL_SESSION')==meta['head'] and OUT.is_dir(),'use --run-full')
        method = args.worker
        require(json.loads((OUT/'manifest.json').read_text())==meta,'identity')
        folder = OUT/method
        folder.mkdir()
        local.requests = requests
        result = local.run(data,method,folder,LIMIT[method],None)
        print(result,flush=True)
        return
    print(meta,flush=True)
    if not args.run_full:
        return
    require(psutil.virtual_memory().available>=10*local.GIB,'need 10 GiB available')
    OUT.mkdir(exist_ok=False)
    (OUT/'manifest.json').write_text(json.dumps(meta,indent=2))
    ref = None
    with (OUT/'summary.jsonl').open('x') as f:
        for method in LIMIT:
            print('U14 Full',method,flush=True)
            proc = subprocess.Popen([sys.executable,'-B',__file__,'--worker',method],
                                    env=dict(os.environ,U14_FULL_SESSION=meta['head'],PYTHONHASHSEED='0'))
            peak = 0
            try:
                child = psutil.Process(proc.pid)
                while proc.poll() is None:
                    try:
                        info = child.memory_info()
                    except psutil.NoSuchProcess:
                        break
                    peak = max(peak,getattr(info,'peak_wset',info.rss))
                    require(peak<12*local.GIB and psutil.virtual_memory().available>4*local.GIB,'memory stop')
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

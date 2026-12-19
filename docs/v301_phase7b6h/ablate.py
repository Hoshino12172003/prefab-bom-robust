"""Phase 6H. One local worker per arm. No dispatch by default."""
import argparse
import gc
import json
import os
import subprocess
import sys
import time
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
for name in ('v301_phase7b6f1','v301_phase7b6g'):
    sys.path.insert(0,str(HERE.parent/name))
import fair
from bounds import derive
from run_full import (ROOT, full, engine, replay_lock, local, require, psutil, lccg,
                      build, snapshot, normalized, semantic_hash, gp)

OUT = ROOT.parent/'v301-7b6h-u14-cuts'
LIMIT = dict(B1=14,B2=14,B3=14,B4=14,D4=3)
BASE = 'eca7fb98fa17d1116e060ada9472e7024479ccc6'
SUMMARY = '92352caad6d5952109c18db34c624c9e6e65e9c38343409c42c810683fe083cb'


def manifest(data):
    meta = fair.manifest(data)
    old = json.loads((fair.OUT/'manifest.json').read_text())
    require(old == dict(meta,head=BASE),'different baseline')
    raw = (fair.OUT/'summary.jsonl').read_bytes()
    require(sha256(raw).hexdigest()==SUMMARY,'reference summary')
    refs = {}
    for line in raw.splitlines():
        r = json.loads(line)
        name = r['method']
        if name in ('BOM','D3'):
            require(r['status']=='CERTIFIED' and
                    sha256((fair.OUT/name/'events.jsonl').read_bytes()).hexdigest()==r['events_sha256'],'reference')
            refs[name] = r
    require(refs['BOM']['levels']==refs['D3']['levels'],'reference mismatch')
    require(not local.git('diff','--name-only',BASE,'HEAD','--','src','docs/v301_phase7b6e',
                          'docs/v301_phase7b6f1','docs/v301_phase7b6','docs/v301_phase7b5b9'),'backend drift')
    rows = derive(data)[0]
    return dict(meta,limits=LIMIT,order=list(LIMIT),references=refs,rows=normalized(rows))


def strengthen(q,rows):
    if q.fixed is not None:
        return q
    return replace(q,cuts=q.cuts+tuple(rows))

def requests(data,method,env,emit):
    arm = method
    rows = derive(data)[0][:int(arm[1])]
    method = 'D3' if arm=='D4' else 'BOM'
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
    log(dict(event='full',method=method,arm=arm,static_rows=rows,root=root,mapping=mapping))
    gen = engine(data,method,log)
    q = next(gen)
    while True:
        q = strengthen(q,rows)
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
            log(dict(event='response',nodes=m.NodeCount,iterations=m.IterCount,status=m.Status,fingerprint=m.Fingerprint,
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

def main():
    p = argparse.ArgumentParser()
    flags = p.add_mutually_exclusive_group()
    flags.add_argument('--run-ablation', action='store_true')
    flags.add_argument('--worker',choices=LIMIT,help=argparse.SUPPRESS)
    args = p.parse_args()
    data = full()
    meta = manifest(data)
    if args.worker:
        require(os.getenv('U14_CUT_SESSION')==meta['head'] and OUT.is_dir(),'use --run-ablation')
        method = args.worker
        require(json.loads((OUT/'manifest.json').read_text())==meta,'identity')
        folder = OUT/method
        folder.mkdir()
        # Dedicated worker process. Historical files and the old launcher are unchanged.
        fair.requests = requests
        result = fair.run(data,method,folder,LIMIT[method],meta['references']['BOM']['levels'])
        print(result,flush=True)
        return
    print(meta['head'],meta['order'],meta['limits'],flush=True)
    print('Available GiB',round(psutil.virtual_memory().available/local.GIB,2),'output',OUT,flush=True)
    if not args.run_ablation:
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
                                    env=dict(os.environ,U14_CUT_SESSION=meta['head'],PYTHONHASHSEED='0'))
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

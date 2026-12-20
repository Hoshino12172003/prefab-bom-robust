"""MP-1 local batch 1. No dispatch without --run-first."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import gurobipy as gp
import psutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = '2b942323316159a58b19512bfc424048530ebd8a'
OUT = ROOT.parent/'v301-7b7e-first'
sys.path[:0] = [str(HERE.parent/n) for n in ('v301_phase7b7d','v301_phase7b5b3')]
import candidate as alg
from panels import panel
from verify_freeze import verify
import local

check = local.check
G = 2**30
local.PARAMS = dict(local.PARAMS,SoftMemLimit=8,MemLimit=12)
local.requests = alg.requests


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def config():
    check(__debug__ and Path.cwd()==ROOT and os.getenv('PYTHONHASHSEED')=='0','root / seed')
    check(gp.gurobi.version()==(13,0,1),'solver version')
    check(not local.git('status','--porcelain') and local.git('rev-parse','HEAD^')==BASE,'dirty or wrong commit')
    check(sha(alg.HERE/'freeze.json')=='11854a02d548053bc0d5a446806b010eecd971463796e1d71674a61bb24859d5','freeze')
    verify()
    rows = json.loads((alg.HERE/'panels.json').read_text())['panels'][:2]
    check(sum(sum(r['caps'].values()) for r in rows)==6948,'quota')
    return dict(rows=rows,head=local.git('rev-parse','HEAD'),runner=sha(Path(__file__)),
                params=local.PARAMS,solver=list(gp.gurobi.version()),parent=BASE)


def load(j,row):
    data = panel('S',1,bool(j))
    check(data.identity()==row['input'],'input')
    return data


def review(data,path,limit,ref):
    result = json.loads((path/'result.json').read_text())
    digest = None
    calls = nodes = dp = gain = static = dynamic = 0
    locks = []
    mapping = alg.lccg.representatives(data.inst)
    def decode(pairs):
        return {tuple(k):v for k,v in pairs}
    with (path/'events.jsonl').open() as f:
        for line in f:
            item = json.loads(line)
            if 'debit' in item:
                calls += 1
                check(item['debit']==calls<=limit and item['request']==digest,'debit')
                check((path/f'{calls:04}.log').stat().st_size>0,'native log')
            if 'event' not in item:
                continue
            e = item['event']
            h = e.pop('digest')
            check(e['parent']==digest and alg.semantic_hash(e)==h,'chain')
            digest = h
            kind = e['event']
            if kind=='response':
                nodes += e['nodes']
                check(e['status'] in (2,3),'status')
                if e['status']==2:
                    check(e['gap']==0,'gap')
            if kind=='added':
                static += e['origin']=='static'
                dynamic += e['origin']=='dynamic'
            if kind=='profile':
                dp += e['dp']
                gain += e['gain']>0
            if kind=='lock':
                plans = {w:tuple(decode(p) for p in e['responses'][j]) for w,j in mapping.items()}
                levels,tr = alg.joint_objectives(data.inst,decode(e['prep']),plans)
                locks.append(alg.normalized(levels[len(locks)]))
                check(locks==e['locks']==alg.normalized(levels[:len(locks)]),'lock')
                check(e['traces']=={w:[v.on_time,v.backlog_vehicle_days] for w,v in tr.items()},'replay')
                check(ref is None or locks==ref[:len(locks)],'arm disagreement')
    check(item.get('closed') and all(item[k]==v for k,v in result.items()) and calls==result['calls'],'closure')
    check(result['method']==path.name and result['status'] in ('CERTIFIED','TIME_LIMIT','METHOD_LIMIT','MEM_LIMIT'),'result')
    if result['status']=='CERTIFIED':
        check(len(locks)==3 and result['levels']==locks,'levels')
    return dict(**result,nodes=nodes,static_rows=static,dynamic_rows=dynamic,dp=dp,
                strict_profiles=gain,events_sha256=sha(path/'events.jsonl'))


def main():
    cfg = config()
    arg = sys.argv[1:]
    print('available GiB',round(psutil.virtual_memory().available/G,2),flush=True)
    if arg==['--check']:
        for j,row in enumerate(cfg['rows']):
            data = load(j,row)
            for arm in row['order']:
                next(alg.progress(data,arm,lambda e:None))
        print('16 first requests OK. No dispatch.')
        return
    if len(arg)==2 and arg[0]=='--worker':
        idx = int(arg[1])
        check(0<=idx<16 and json.loads((OUT/'manifest.json').read_text())==cfg,'worker')
        j,k = divmod(idx,8)
        row = cfg['rows'][j]
        arm = row['order'][k]
        path = OUT/row['name']/arm
        token = OUT/f'{idx}.ticket'
        check(token.is_file() and token.read_text()==str(os.getppid()),'session')
        path.mkdir(exist_ok=False)
        local.run(load(j,row),arm,path,row['caps'][arm],json.loads((path.parent/'reference.json').read_text()))
        return
    check(arg==['--run-first'],'use --check or --run-first')
    for j,row in enumerate(cfg['rows']):
        data = load(j,row)
        ref = None
        for k,arm in enumerate(row['order']):
            idx = 8*j+k
            path = OUT/row['name']/arm
            if path.exists():
                result = review(data,path,row['caps'][arm],ref)
                check(json.loads((path/'verified.json').read_text())['events_sha256']==result['events_sha256'],'unverified')
            else:
                check(psutil.virtual_memory().available>=16*G,'need 16 GiB free before next arm')
                if not OUT.exists():
                    OUT.mkdir()
                    (OUT/'manifest.json').write_text(json.dumps(cfg,indent=2))
                check(json.loads((OUT/'manifest.json').read_text())==cfg,'changed session')
                path.parent.mkdir(exist_ok=True)
                (path.parent/'reference.json').write_text(json.dumps(ref))
                with (OUT/f'{idx}.ticket').open('x') as f:
                    f.write(str(os.getpid()))
                print(idx+1,'/16',row['name'],arm,flush=True)
                p = subprocess.Popen([sys.executable,'-B',__file__,'--worker',str(idx)])
                peak = 0
                try:
                    proc = psutil.Process(p.pid)
                    while p.poll() is None:
                        try:
                            mem = proc.memory_info()
                        except psutil.NoSuchProcess:
                            break
                        peak = max(peak,getattr(mem,'peak_wset',mem.rss))
                        check(peak<=12*G and psutil.virtual_memory().available>=4*G,'memory guard')
                        time.sleep(.15)
                    check(p.wait()==0,'worker failure')
                finally:
                    if p.poll() is None:
                        p.kill()
                        p.wait()
                result = review(data,path,row['caps'][arm],ref)
                result['peak_MiB'] = round(peak/2**20,2)
                (path/'verified.json').write_text(json.dumps(result))
                with (OUT/'summary.csv').open('a',newline='') as f:
                    writer = csv.writer(f)
                    if not idx:
                        writer.writerow(['panel',*result])
                    writer.writerow([row['name'],*result.values()])
                print(result,flush=True)
            if result['levels'] is not None:
                ref = result['levels']
    print('Batch closed',OUT/'summary.csv')


if __name__=='__main__':
    main()

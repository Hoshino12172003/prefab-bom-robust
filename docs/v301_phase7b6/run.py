"""One-shot multi-network comparison. Reuse historical debit, native log and solver checks."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import time

import gurobipy as gp
import psutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for relative in ('src','docs/v301_phase7b5b3','docs/v301_phase7b5b6','docs/v301_phase7b5b9'):
    sys.path.insert(0,str(ROOT/relative))
import local
from local import git,check,GIB
from arms import requests
from prefab_v301.benchmark_c import load
from arsr import reduce_panel

BASE = '04ae9f1d0cd9d566a659895c7087b42df8a58c69'
ARMS = ('D','G','adaptive')
SIZES = tuple('C-'+name+'-R32' for name in ('S-02','S-03','M-01','M-02','L-01','L-02'))+('C-S-02-R128','C-S-03-R128')
OUT = ROOT.parent/'v301-7b6-local'
local.METHODS = ARMS
local.requests = requests


def freeze(n):
    check(n in SIZES and gp.gurobi.version()==(13,0,1),'environment')
    check(not git('status','--porcelain') and git('rev-parse','HEAD^')==BASE,'baseline')
    name,risk=n.rsplit('-R',1)
    data=load(name,int(risk))
    with (ROOT/'docs/v301_phase7b2/instances.csv').open() as f:
        row,=[a for a in csv.DictReader(f) if a['id']==n]
    check(data.identity()==row['input_sha256'] and n==data.inst.experiment_id,'identity')
    arms=ARMS if risk=='32' else ARMS+('G+D+R+J','no_bounds','no_reuse','no_rank')
    shift=SIZES.index(n)%3
    arms=arms[shift:]+arms[:shift]
    if n==SIZES[-1]:
        arms=arms[::-1]
    reduced,_,proof = reduce_panel(data)
    r = len(reduced.inst.scenarios)-1
    limits = {m:3 if m=='D' else 3+4*r+r*(r+1)//2 for m in arms}
    return data,dict(instance=row,reduced=reduced.identity(),tracks=list(reduced.inst.scenarios),
                     head=git('rev-parse','HEAD'),params=local.PARAMS,seconds=3600,
                     limits=limits,gurobi=list(gp.gurobi.version()),order=list(arms))


def main(n):
    data,manifest=freeze(n)
    print(n,manifest['limits'],flush=True)
    if sys.argv[1]=='--check':
        return
    dest=OUT/data.inst.experiment_id
    methods=manifest['order']
    if sys.argv[1]=='--worker':
        m=sys.argv[3]
        check(json.loads((dest/'manifest.json').read_text())==manifest,'worker identity')
        check(m in methods and not (dest/m).exists(),'duplicate')
        (dest/m).mkdir()
        local.run(data,m,dest/m,manifest['limits'][m],json.loads(sys.argv[4]))
        return
    check(sys.argv[1]=='--run' and psutil.virtual_memory().available>=12*GIB,'admission')
    for k in SIZES[:SIZES.index(n)]:
        check((OUT/k/'verified.json').is_file(),'prior review missing')
    dest.mkdir(parents=True,exist_ok=False)
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2))
    ref=None
    with (dest/'summary.csv').open('x',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('method status calls masters cuts solver_s wall_s levels peak_MiB'.split())
        for m in methods:
            proc=subprocess.Popen([sys.executable,'-B',__file__,'--worker',str(n),m,json.dumps(ref)])
            peak=0
            try:
                child=psutil.Process(proc.pid)
                while proc.poll() is None:
                    try:
                        info=child.memory_info()
                    except psutil.NoSuchProcess:
                        break
                    peak=max(peak,getattr(info,'peak_wset',info.rss))
                    check(peak<12*GIB and psutil.virtual_memory().available>4*GIB,'memory')
                    time.sleep(.1)
                check(proc.wait()==0,'worker stopped')
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
            row=json.loads((dest/m/'result.json').read_text())
            writer.writerow([*row.values(),round(peak/2**20,1)])
            f.flush()
            print(row,flush=True)
            check(row['status'] in ('CERTIFIED','TIME_LIMIT','MEM_LIMIT','METHOD_LIMIT'),'worker error')
            if row['status']=='CERTIFIED':
                ref=row['levels']
    from review import verify
    verify(n)


if __name__=='__main__':
    main(sys.argv[2])

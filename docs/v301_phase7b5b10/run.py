"""One-shot C-S-01 comparison. Reuse historical debit, native log and solver checks."""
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
from adaptive import requests
from arsr import reduce_panel

BASE = '764fbdd6b480b3882f301b04e7affab38ddadb7b'
ARMS = ('D','G','G+D+R+J','adaptive')
SIZES = (16,32,64,128)
OUT = ROOT.parent/'v301-7b5b10-local'
local.METHODS = ARMS
local.requests = requests


def freeze(n):
    check(n in SIZES and gp.gurobi.version()==(13,0,1),'environment')
    check(not git('status','--porcelain') and git('rev-parse','HEAD^')==BASE,'baseline')
    data,row,_ = local.plan(n)
    reduced,_,proof = reduce_panel(data)
    r = len(reduced.inst.scenarios)-1
    limits = {m:3 if m=='D' else 3+4*r+r*(r+1)//2 for m in ARMS}
    return data,dict(instance=row,reduced=reduced.identity(),tracks=list(reduced.inst.scenarios),
                     head=git('rev-parse','HEAD'),params=local.PARAMS,seconds=3600,
                     limits=limits,gurobi=list(gp.gurobi.version()),order=list(ARMS))


def main(n):
    data,manifest=freeze(n)
    print(n,manifest['limits'],flush=True)
    if sys.argv[1]=='--check':
        return
    dest=OUT/data.inst.experiment_id
    if sys.argv[1]=='--worker':
        m=sys.argv[3]
        check(json.loads((dest/'manifest.json').read_text())==manifest,'worker identity')
        check(m in ARMS and not (dest/m).exists(),'duplicate')
        (dest/m).mkdir()
        local.run(data,m,dest/m,manifest['limits'][m],json.loads(sys.argv[4]))
        return
    check(sys.argv[1]=='--run' and psutil.virtual_memory().available>=12*GIB,'admission')
    for k in SIZES[:SIZES.index(n)]:
        check((OUT/f'C-S-01-R{k}'/'verified.json').is_file(),'prior review missing')
    dest.mkdir(parents=True,exist_ok=False)
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2))
    ref=None
    with (dest/'summary.csv').open('x',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('method status calls masters cuts solver_s wall_s levels peak_MiB'.split())
        for m in ARMS:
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
            check(row['status']=='CERTIFIED','stop on incomplete')
            ref=row['levels']


if __name__=='__main__':
    main(int(sys.argv[2]))

"""Local U14 regression only. Default checks all inputs without solving."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
for rel in ('src','docs/v301_phase7b5b3','docs/v301_phase7b5b7','docs/v301_phase7b5b8'):
    sys.path.insert(0,str(ROOT/rel))
from audit import source, validate, SIZES, panel, require
from history_screen import inputs, small_trace, replay
from prefab_v301 import lccg
import local
import psutil

def check_inputs():
    require(Path.cwd()==ROOT and __debug__, 'run from repository root without -O')
    raw = source()
    for size,last in SIZES.items():
        i = inputs(size)
        validate(i,last,raw)
        print(size, sum(o.quantity for o in i.orders.values()),len(i.orders),len(i.scenarios),flush=True)
    data = panel('Small')
    i = data.inst
    x,y = small_trace(i)
    for w in i.scenarios:
        tr = replay(i,'POST',x,y,scenario=w,protection={})
        require((tr.on_time,tr.backlog_vehicle_days)==(2000,0),'small witness')
    task = next(lccg.progress(data,METHOD,lambda e: None))
    print('First master',task.tracks,'input',data.identity(),flush=True)
    return data

METHOD = 'G+D+R+J'
if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-small', action='store_true')
    args = parser.parse_args()
    data = check_inputs()
    if args.run_small:
        require(not local.git('status','--porcelain') and psutil.virtual_memory().available>=12*local.GIB,'clean checkout and 12 GiB free required')
        folder = ROOT.parent/'v301-7b6d-u14-small'
        folder.mkdir(exist_ok=False)
        meta = dict(head=local.git('rev-parse','HEAD'),input=data.identity(),method=METHOD,
                    limit=12,params=local.PARAMS,expected=[2000,0,0])
        (folder/'manifest.json').write_text(json.dumps(meta,indent=2))
        local.requests = lccg.requests
        result = local.run(data,METHOD,folder,meta['limit'],meta['expected'])
        print(result)
        require(result['status']=='CERTIFIED','stop without retry')

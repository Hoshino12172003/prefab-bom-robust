"""Second batch and separately registered paired ablations. Run from repo root."""
import importlib.util
import json
import os
import subprocess
import sys
import time
import csv
import psutil
import run
from run import alg,local,check,sha,ROOT,G,review,verify,panel,gp

BASE='2d2d68281ccd2b7c03dfc4f04acae02406f948d6'
OFF=['no_reuse','no_bounds','no_rank']


def disabled(mode):
    # Private copy of the frozen controller. Only the existing adaptive switch changes.
    check(mode in OFF,'mode')
    spec=importlib.util.spec_from_file_location('ablation',alg.__file__)
    clone=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(clone)
    clone.adaptive=lambda data,record: alg.adaptive(data,record,mode)
    def requests(data,method,env,emit):
        check(method==mode,'ablation binding')
        return clone.requests(data,'B',env,emit)
    return requests


def config():
    check(__debug__ and ROOT==run.Path.cwd() and os.getenv('PYTHONHASHSEED')=='0','root or seed')
    check(gp.gurobi.version()==(13,0,1) and not local.git('status','--porcelain')
          and local.git('rev-parse','HEAD^')==local.git('rev-parse','746e6720'),'version or checkout')
    check(sha(alg.HERE/'freeze.json')=='11854a02d548053bc0d5a446806b010eecd971463796e1d71674a61bb24859d5','freeze')
    verify()
    rows=json.loads((alg.HERE/'panels.json').read_text())['panels'][2:12]
    # All ten primary panels first. Independent supplemental block follows.
    extras=[]
    for j,r in enumerate(rows):
        n=j%3
        extras.append(dict(r,order=OFF[n:]+OFF[:n],caps={a:r['caps']['B'] for a in OFF}))
    return dict(rows=rows+extras,params=local.PARAMS,head=local.git('rev-parse','HEAD'),
                runner=sha(run.Path(__file__)),supplement='B with one historical switch off')


def load(j,row):
    n=j%10+2
    data=panel('S' if n<6 else 'M',n%6//2+1,bool(n%2))
    check(data.identity()==row['input'],'input')
    return data


OUT=ROOT.parent/'v301-7b7e-second'


def main():
    cfg = config()
    arg = sys.argv[1:]
    print('available GiB',round(psutil.virtual_memory().available/G,2),flush=True)
    if arg==['--check']:
        for j,row in enumerate(cfg['rows']):
            data = load(j,row)
            for arm in row['order']:
                next(alg.progress(data,'B' if arm in OFF else arm,lambda e:None))
        print('110 first requests OK. No dispatch.')
        return
    if len(arg)==2 and arg[0]=='--worker':
        idx = int(arg[1])
        check(0<=idx<110 and json.loads((OUT/'manifest.json').read_text())==cfg,'worker')
        j,k = divmod(idx,8) if idx<80 else divmod(idx-80,3)
        if idx>=80:
            j+=10
        row = cfg['rows'][j]
        arm = row['order'][k]
        path = OUT/row['name']/arm
        token = OUT/f'{idx}.ticket'
        check(token.is_file() and token.read_text()==str(os.getppid()),'session')
        path.mkdir(exist_ok=False)
        if arm in OFF:
            local.requests=disabled(arm)
        local.run(load(j,row),arm,path,row['caps'][arm],json.loads((path.parent/'reference.json').read_text()))
        return
    check(arg==['--run-second'],'use --check or --run-second')
    for j,row in enumerate(cfg['rows']):
        data = load(j,row)
        ref = None
        if j>=10:
            bfile=OUT/row['name']/'B'/'verified.json'
            ref=json.loads(bfile.read_text())['levels']
            check(ref is not None,'missing certified B reference')
        for k,arm in enumerate(row['order']):
            idx = 8*j+k if j<10 else 80+3*(j-10)+k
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
                print(idx+1,'/110',row['name'],arm,flush=True)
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
                with (path/'events.jsonl').open() as log:
                    kinds=[json.loads(line).get('event',{}).get('event') for line in log]
                result.update(reuses=kinds.count('reuse'),added_tracks=kinds.count('add'))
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

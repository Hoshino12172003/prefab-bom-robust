"""Local opt-in pilot. No automatic continuation or retries."""
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path
import psutil
import availability as a
sys.path.insert(0,str(a.HERE.parent/'v301_phase7b7e'))
import run as old

ROOT = old.ROOT
OUT = ROOT.parent/'v301-7b7h-pilot'
BASE = 'b213cbd59e7604d163e059b0a3dc891afb8a8057'
check = old.check
old.local.requests = a.requests


def design():
    panels = []
    for j,(size,multi) in enumerate([('S',False),('S',True),('M',False),('M',True)]):
        data = a.holdout(size,multi)
        r = len(set(a.lccg.representatives(data.inst).values()))
        arms = a.ARMS[j:]+a.ARMS[:j]
        panels.append(dict(name=data.inst.experiment_id,size=size,multi=multi,input=data.identity(),
                           order=list(arms),limits={k:3 if k.startswith('D') else 3*r*r for k in arms}))
    return dict(execution_authorized=False,panels=panels,params=old.local.PARAMS,
                solver=[13,0,1],base=BASE)


def load(row):
    data = a.holdout(row['size'],row['multi'])
    check(data.identity()==row['input'],'identity')
    return data


def main():
    cfg = json.loads((a.HERE/'pilot.json').read_text())
    check(__debug__ and Path.cwd()==ROOT and os.environ.get('PYTHONHASHSEED')=='0','root/seed')
    check(cfg==design() and list(old.gp.gurobi.version())==cfg['solver'],'protocol')
    if sys.argv[1:]==['--check']:
        old.verify()
        for row in cfg['panels']:
            data = load(row)
            first = {arm:next(a.progress(data,arm,lambda e:None)) for arm in row['order']}
            check(first['DA'].cuts==first['BA'].cuts and first['B']==first['BScreen'],'matched')
            print(row['name'],len(first['DA'].cuts),sum(row['limits'].values()))
        return
    git = old.local.git
    check(git('rev-parse','HEAD^')==BASE and not git('status','--porcelain'),'head or dirty')
    cfg['head'] = git('rev-parse','HEAD')
    tasks = [(row,arm) for row in cfg['panels'] for arm in row['order']]
    if len(sys.argv)==3 and sys.argv[1]=='--worker':
        j = int(sys.argv[2])
        check(0<=j<len(tasks) and json.loads((OUT/'session.json').read_text())==cfg,'session')
        ticket = json.loads((OUT/f'{j}.json').read_text())
        check(ticket['parent']==os.getppid(),'ticket')
        row,arm = tasks[j]
        dest = OUT/row['name']/arm
        dest.mkdir(parents=True,exist_ok=False)
        old.local.run(load(row),arm,dest,row['limits'][arm],ticket['ref'])
        return
    check(sys.argv[1:]==['--run-pilot'],'use --check or --run-pilot')
    old.verify()
    OUT.mkdir(exist_ok=False)
    (OUT/'session.json').write_text(json.dumps(cfg,indent=2))
    refs = {}
    for j,(row,arm) in enumerate(tasks):
        name = row['name']
        ref = refs.get(name)
        check(psutil.virtual_memory().available>=16*old.G,'need 16 GiB free')
        with (OUT/f'{j}.json').open('x') as f:
            json.dump(dict(parent=os.getpid(),ref=ref),f)
        print(j+1,len(tasks),name,arm,flush=True)
        peak = 0
        with subprocess.Popen([sys.executable,'-B',__file__,'--worker',str(j)]) as p:
            try:
                proc = psutil.Process(p.pid)
                while p.poll() is None:
                    try:
                        m = proc.memory_info()
                    except psutil.NoSuchProcess:
                        break
                    peak = max(peak,getattr(m,'peak_wset',m.rss))
                    check(peak<=12*old.G and psutil.virtual_memory().available>=4*old.G,'memory')
                    time.sleep(.15)
                check(p.wait()==0,'worker failed')
            finally:
                if p.poll() is None:
                    p.kill()
        dest = OUT/name/arm
        result = old.review(load(row),dest,row['limits'][arm],ref)
        result['peak_MiB'] = round(peak/2**20,2)
        events = (json.loads(line).get('event',{}) for line in (dest/'events.jsonl').open())
        result['screened'] = sum(e.get('event')=='availability_reject' for e in events)
        (dest/'verified.json').write_text(json.dumps(result))
        with (OUT/'summary.csv').open('a',newline='') as f:
            writer = csv.writer(f)
            if not j:
                writer.writerow(['panel',*result])
            writer.writerow([name,*result.values()])
        print(result,flush=True)
        check(result['status']=='CERTIFIED','uncertified, stop')
        refs[name] = result['levels']


if __name__=='__main__':
    main()


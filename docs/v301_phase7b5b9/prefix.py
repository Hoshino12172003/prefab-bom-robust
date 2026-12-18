"""Stop at the first adaptive task for which the archive has no matching evidence."""
import csv
import json
from adaptive import adaptive
from arsr import load,reduce_panel
from paired import HERE,number
from pool import gp,snapshot,symbolic,Pool
from prefab_v301 import lccg
from prefab_v301.direct_preflight import normalized,semantic_hash
from prefab_v301.adapter import require


def prefix(n,env):
    original=load('C-S-01',n)
    data,_,_=reduce_panel(original)
    folder=HERE.parents[2]/'v301-7b5b3-local'/('C-S-01-R'+str(n))/'G+D+R+J+U'
    prior=None
    archive={}
    with (folder/'events.jsonl').open() as f:
        for line in f:
            e=json.loads(line).get('event')
            if not e:
                continue
            digest=e.pop('digest')
            require(e['parent']==prior and semantic_hash(e)==digest,'chain')
            prior=digest
            if e['event']=='screen':
                require(e['identity']==original.identity(),'root')
            if e['event']=='request':
                req=e
            if e['event']=='response':
                archive.setdefault(semantic_hash(req['task']),[]).append((req,e,digest))
    log=[]
    engine=adaptive(data,log.append)
    q=next(engine)
    pool=Pool(data,env)
    try:
        return follow(n,env,data,archive,engine,q,log,pool)
    finally:
        pool.close()


def follow(n,env,data,archive,engine,q,log,pool):
    count=0
    while True:
        candidates=archive.get(semantic_hash(normalized(q)))
        fresh=lccg.build(data,q,env)
        try:
            require(symbolic(snapshot(pool.get(q)))==symbolic(snapshot(fresh)),'adaptive pool drift')
        finally:
            fresh.model.dispose()
        if not candidates:
            engine.close()
            return (n,count,'master' if q.fixed is None else 'oracle','+'.join(q.tracks),
                    len(q.cuts),sum(e['event']=='reuse' for e in log),'NO_MATCH')
        req,e,digest=candidates.pop(0)
        d=lccg.build(data,q,env)
        try:
            snap=snapshot(d)
            require(snap[3]==req['matrix'] and d.identity==req['input'],'matrix')
            require(e['status'] in (2,3),'status')
            ans=None if e['status']==3 else lccg.verify_vector(
                d,snap,q,e['values'],number(e['objective']),number(e['bound']))
            count+=1
        finally:
            d.model.dispose()
        try:
            q=engine.send((ans,digest))
        except StopIteration:
            return n,count,'end','',len(q.cuts),sum(e['event']=='reuse' for e in log),'REPLAY_ONLY'


if __name__=='__main__':
    with gp.Env(empty=True) as env:
        env.setParam('LogToConsole',0)
        env.start()
        rows=[prefix(n,env) for n in (32,64,128)]
    with (HERE/'prefix.csv').open('w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([['R','matched','next','tracks','cuts','reuse','status'],*rows])
    print(rows)

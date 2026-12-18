"""Independent rebuilding of adaptive tasks and replay of every reused flow."""
from verify import *
from fractions import Fraction
from prefab_v301 import lccg
from prefab_v301.bom_cuts import Cut
from prefab_v301.direct_check import matrix
from prefab_v301.verification import replay
from pool import Pool, snapshot, symbolic, gp


def audit(n,env):
    data,_,_=reduce_panel(load('C-S-01',n))
    root=Path('../v301-7b5b10-local')/data.inst.experiment_id
    pool=Pool(data,env)
    saved={}
    hits=count=0
    try:
        for line in (root/'adaptive/events.jsonl').read_text().splitlines():
            e=json.loads(line).get('event')
            if not e:
                continue
            if e['event']=='request':
                r=e['task']
                cuts=tuple(Cut(tuple(c['source']),c['z'],c['b'],tuple((tuple(s),q) for s,q in c['stock']),c['rhs']) for c in r['cuts'])
                task=lccg.Request(tuple(r['tracks']),tuple(r['locks']),cuts,
                      None if r['fixed'] is None else tuple(decode(r['fixed']).items()),
                      None if r['target'] is None else tuple(r['target']))
                live=pool.get(task)
                keys=list(live.v)
                snap=snapshot(live)
                require(e['matrix']==snap[3] and e['input']==live.identity,'identity')
            if e['event']=='response':
                fresh=lccg.build(data,task,env)
                try:
                    ref=matrix(fresh)
                    require(symbolic(ref)==symbolic(snap) and fresh.model.ModelSense==live.model.ModelSense,'matrix')
                    count+=1
                    if e['status']==2:
                        v=dict(zip(keys,e['values'],strict=True))
                        saved[e['digest']]=lccg.verify_vector(fresh,ref,task,[v[k] for k in fresh.v],
                                                             num(e['objective']),num(e['bound']))
                finally:
                    fresh.model.dispose()
            if e['event']=='reuse':
                parent=saved[e['parent_response']]
                master=saved[e['master']]
                p=parent.responses[e['source']]
                require(semantic_hash([sorted(a.items()) for a in p])==e['trace'],'trace id')
                x=replay(data.inst,'PRE',master.prep,{}).terminal
                tr=replay(data.inst,'POST',*p,scenario=e['track'],protection=x)
                require(tr.on_time==e['otd']>=e['target'][0] and
                        tr.backlog_vehicle_days==e['bd']<=e['target'][1],'threshold')
                hits+=1
        print(n,count,hits,flush=True)
    finally:
        pool.close()


if __name__=='__main__':
    with gp.Env(empty=True) as env:
        env.setParam('LogToConsole',0)
        env.start()
        for n in (16,32,64,128):
            audit(n,env)

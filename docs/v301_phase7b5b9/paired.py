"""Paired construction and counterfactual hits on unchanged historical requests."""
import csv
import json
from fractions import Fraction
from pathlib import Path
from time import perf_counter
from adaptive import Bank
from pool import Pool,snapshot,symbolic,gp
from prefab_v301 import lccg
from prefab_v301.direct_check import matrix
from prefab_v301.direct_preflight import normalized,semantic_hash
from prefab_v301.benchmark_c import load
from prefab_v301.adapter import require
from prefab_v301.verification import replay
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"v301_phase7b5b3"))
from online import reduce_panel

HERE = Path(__file__).resolve().parent


def number(v):
    return float(Fraction(*v['rational'])) if isinstance(v,dict) else v


def run(n,env):
    original = load('C-S-01',n)
    data,_ = reduce_panel(original)
    folder = HERE.parents[2]/'v301-7b5b3-local'/('C-S-01-R'+str(n))/'G+D+R+J+U'
    engine = lccg.progress(data,'G+D+R+J',lambda _:None)
    q = next(engine)
    pool = Pool(data,env)
    bank = Bank(data.inst)
    live = Bank(data.inst)
    prev = None
    records = []
    done = False
    try:
        with (folder/'events.jsonl').open() as f:
            for line in f:
                e = json.loads(line).get('event')
                if not e:
                    continue
                digest = e.pop('digest')
                require(e['parent']==prev and semantic_hash(e)==digest,'chain')
                prev = digest
                if e['event']=='screen':
                    require(e['identity']==original.identity() and e['reduced']==data.identity(),'panel')
                if e['event']=='request':
                    require(not done and normalized(q)==e['task'],'different request')
                    t = perf_counter()
                    fresh = lccg.build(data,q,env)
                    try:
                        t1 = perf_counter()
                        ref = matrix(fresh)
                        t2 = perf_counter()
                        fast = snapshot(fresh)
                        t3 = perf_counter()
                        require(ref==fast and ref[3]==e['matrix'] and fresh.identity==e['input'],'matrix')
                        before = perf_counter()
                        d = pool.get(q)
                        t4 = perf_counter()
                        snap = snapshot(d)
                        t5 = perf_counter()
                        require(d.identity==fresh.identity and symbolic(snap)==symbolic(ref)
                                and d.model.ModelSense==fresh.model.ModelSense,'pool matrix')
                        keys = list(fresh.v)
                    finally:
                        fresh.model.dispose()
                    hit = retained = None
                    if q.fixed is not None:
                        stock = replay(data.inst,'PRE',dict(q.fixed),{}).terminal
                        retained = live.find(q.tracks[0],*q.target,stock)
                        hit = bank.find(q.tracks[0],*q.target,stock)
                    records.append([n,len(records)+1,'master' if q.fixed is None else 'oracle',
                                    int(bool(hit)),int(bool(retained)),retained[1]["parent_response"] if retained else "",t1-t,t2-t1,t3-t2,t4-before,t5-t4,ref[3],snap[3]])
                if e['event']!='response':
                    continue
                ans = None
                if e['status']==2:
                    vals = dict(zip(keys,e['values'],strict=True))
                    ans = lccg.verify_vector(d,snap,q,[vals[k] for k in d.v],
                                            number(e['objective']),number(e['bound']))
                    stock = replay(data.inst,'PRE',ans.prep,{}).terminal
                    for w,plan in ans.responses.items():
                        bank.add(w,plan,stock,digest)
                        if not retained:
                            live.add(w,plan,stock,digest)
                else:
                    require(e['status']==3 and q.fixed is not None and not hit,'infeasible collision')
                try:
                    q = engine.send(ans)
                except StopIteration as stop:
                    done = True
                    scores = stop.value
        require(done,'incomplete')
        print(n,scores,len(records),sum(r[3] for r in records),flush=True)
        return records
    finally:
        pool.close()


if __name__=='__main__':
    with gp.Env(empty=True) as env:
        env.setParam('LogToConsole',0)
        env.start()
        rows = [row for n in (32,64,128) for row in run(n,env)]
    with (HERE/'paired.csv').open('w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([['R','seq','role','prior_hit','skip_safe','witness_parent','build_s','original_s','batch_s',
                                  'pool_s','pooled_snapshot_s','original_hash','pooled_hash'],*rows])

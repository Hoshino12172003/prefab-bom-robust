"""Sufficient full-service certificates for frozen C-v1. No solver."""
import csv
import json
from collections import Counter
from pathlib import Path
from prefab_v301.benchmark_c import load
from prefab_v301.verification import replay
from prefab_v301.benchmark_c import DATA

OUT = Path(__file__).resolve().parent
LOCAL = OUT.parents[2]/'v301-7b5-local'


def construct(i, w):
    # Process orders in deadline order. Reserve each complete batch backwards.
    producer = {s:a for a in i.activities.values() for s,q in a.outputs}
    cap = i.scenarios[w].post_caps
    starts,used,sends = Counter(),Counter(),{}
    def fill(s,deadline,qty):
        a = producer[s]
        assert a.outputs==((s,1),) and len(a.uses)==1
        (r,unit), = a.uses
        for t in range(deadline-a.lead,-1,-1):
            if a.order_id and t<i.orders[a.order_id].release:
                break
            take = min(qty,(cap[r][t]-used[t,r])//unit)
            if take:
                starts[t,a.id] += take
                used[t,r] += take*unit
                for part,c in a.inputs:
                    if not fill(part,t,c*take):
                        return False
                qty -= take
                if not qty:
                    return True
        return False
    for o in sorted(i.orders.values(),key=lambda o:(o.due,o.id)):
        if not fill(o.shipment,o.due,o.quantity):
            return None
        sends[o.due,o.id]=o.quantity
    return starts,sends


def screen(i):
    total = sum(o.quantity for o in i.orders.values())
    valid = {}
    for w in i.scenarios:
        pair = construct(i,w)
        if pair:
            tr = replay(i,'POST',*pair,scenario=w,protection={})
            assert (tr.on_time,tr.backlog_vehicle_days)==(total,0)
            valid[w]=pair
    return valid


def history(n,m,plans):
    data=load('C-S-01',n)
    i=data.inst
    path=LOCAL/i.experiment_id
    assert json.loads((path/'manifest.json').read_text())['instance']['input_sha256']==data.identity()
    for line in (path/m/'events.jsonl').open():
        e=json.loads(line).get('event',{})
        if e.get('event')=='request':
            task=e['task']
            if task['fixed'] is None:
                continue
            w,=task['tracks']
            z,b=task['target']
            pre=replay(i,'PRE',{tuple(k):v for k,v in task['fixed']},{})
            hit=False
            if w in plans:
                tr=replay(i,'POST',*plans[w],scenario=w,protection=pre.terminal)
                hit=tr.on_time>=z and tr.backlog_vehicle_days<=b
            key=e['digest']
        if e.get('event')=='response' and task['fixed'] is not None:
            assert e['status'] in (2,3)
            if hit:
                assert e['status']==2 and e['objective']==76
            yield n,m,len(task['locks'])+1,w,z,b,key,int(hit),e['status']


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    i=load('C-S-01',128).inst
    plans=screen(i)
    print(len(plans),sorted(set(i.scenarios)-plans.keys()))
    with (OUT/'requests.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('panel method level scenario z b request_sha256 full_service native_status'.split())
        for n in (32,64,128):
            for m in ('G','G+D+R+J'):
                rows=list(history(n,m,plans))
                writer.writerows(rows)
                print(n,m,len(rows),sum(r[-2] for r in rows),sum(r[-1]==3 for r in rows))

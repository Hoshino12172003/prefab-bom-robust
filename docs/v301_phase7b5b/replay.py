"""Offline R32 replay. No solver dispatch. Writes timings only."""
from collections import Counter
import csv
from fractions import Fraction
import json
import os
from pathlib import Path
from tempfile import TemporaryFile
from time import perf_counter as now
from unittest.mock import patch

from prefab_v301 import lccg as alg
from prefab_v301.direct_milp import Direct, gp
from prefab_v301.direct_check import matrix
from prefab_v301.direct_preflight import normalized, semantic_hash
from prefab_v301.benchmark_c import load

OUT = Path(__file__).resolve().parent
BASE = OUT.parents[2]/'v301-7b5-local'


def number(x):
    return float(Fraction(*x['rational'])) if isinstance(x,dict) else x


def timed(fn, *args):
    start = now()
    result = fn(*args)
    return result, now()-start


def measure(method):
    data = load('C-S-01',32)
    folder = BASE/'C-S-01-R32'/method
    assert json.loads((folder.parent/'manifest.json').read_text())['instance']['input_sha256']==data.identity()
    counters = Counter()

    def meter(fn,key):
        def wrapped(*args,**kwargs):
            start = now()
            result = fn(*args,**kwargs)
            counters[key] += now()-start
            return result
        return wrapped

    rows = []
    engine = alg.progress(data,method,lambda e: None)
    task = next(engine)
    parent = None
    with gp.Env(empty=True) as env, TemporaryFile(dir=OUT) as scratch,          patch.object(Direct,'_var',meter(Direct._var,'var')),          patch.object(Direct,'_row',meter(Direct._row,'row')),          patch.object(alg.Resources,'first',meter(alg.Resources.first,'separation')):
        env.setParam('LogToConsole',0)
        env.start()
        for line in (folder/'events.jsonl').open():
            e = json.loads(line).get('event')
            if not e:
                continue
            digest = e.pop('digest')
            h,hash_s = timed(semantic_hash,e)
            assert h==digest and e['parent']==parent
            parent = h
            if e['event']=='request':
                assert normalized(task)==e['task']
                counters.clear()
                d,build = timed(alg.build,data,task,env)
                snap,t1 = timed(matrix,d)
                assert snap[3]==e['matrix'] and d.identity==e['input']
                first_hash = hash_s
                domains = Counter(k[0] for k in d.v)
            if e['event']!='response':
                continue
            _,t2 = timed(lambda: matrix(d)[3]==snap[3])
            assert _
            answer = None
            verify = 0
            if e['status']==2:
                answer,verify = timed(alg.verify_vector,d,snap,task,e['values'],
                                      number(e['objective']),number(e['bound']))
            else:
                assert e['status']==3 and task.fixed is not None
            d.model.dispose()
            blob,encode = timed(json.dumps,e)
            start = now()
            scratch.write((blob+'\n').encode())
            scratch.flush()
            os.fsync(scratch.fileno())
            sync = now()-start
            start = now()
            try:
                nxt = engine.send(answer)
            except StopIteration as stop:
                assert stop.value==(61,23,Fraction(77,5))
                nxt = None
            step = now()-start
            rows.append([method,len(rows)+1,'master' if task.fixed is None else 'oracle',
                         len(task.locks)+1,sum(domains.values()),domains['U'],domains['y'],
                         build,counters['var'],counters['row'],t1+t2,verify,counters['separation'],
                         step-counters['separation'],first_hash+hash_s,encode,sync,number(e['runtime'])])
            task = nxt
    assert task is None
    return rows


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    rows = measure('G+D+R+J')+measure('G')
    with (OUT/'timings.csv').open('w',newline='') as f:
        csv.writer(f).writerows(['method call role level vars U y build var_in_build row_in_build two_snapshots verify separation other_transition hash_pair encode_response sync_response historical_solver'.split(),*rows])

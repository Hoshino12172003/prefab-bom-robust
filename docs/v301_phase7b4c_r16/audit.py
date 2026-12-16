"""Offline ledger, native log and full-panel witness audit. No solver calls."""
import csv
import json
from fractions import Fraction
from pathlib import Path

from prefab_v301.benchmark_c import load
from prefab_v301.direct_preflight import semantic_hash
from prefab_v301.lccg import joint_objectives, representatives

root = Path(__file__).resolve().parent
run = root/'run'
data = load('C-S-01',16)


def number(x):
    return Fraction(*x['rational']) if isinstance(x,dict) else x


def plan(items):
    return {tuple(k):v for k,v in items}


def audit():
    records = list(map(json.loads,(run/'ledger.jsonl').read_text().splitlines()))
    assert records[0]['input']==data.identity()
    limits = records[0]['limits']
    calls, summary, tracks = [], [], []
    pending = None
    for row in records[1:-1]:
        if 'debit' in row:
            assert pending is None and row['request']==parent and row['method']==method
            pending = row['debit']
            assert pending==len(calls)+1
        elif 'certified' in row:
            assert pending==row['certified']==len(calls) and row['status']==calls[-1][4]
            pending = None
        elif 'completed' in row:
            assert level==3 and row['levels']==reference and row['method']==method
            subset = calls[start:]
            assert len(subset)==row['completed']<=limits[method]
            summary.append([method,len(subset),sum(c[2]=='master' for c in subset),
                            sum(c[4]==3 for c in subset),cuts,round(sum(c[-1] for c in subset),4)])
        else:
            e = row['event']
            kind = e['event']
            if kind=='input':
                method = row['method']
                parent, start, level, cuts = None, len(calls), 0, 0
                mapping = e['representatives']
                assert e['identity']==data.identity()
                assert mapping==(representatives(data.inst) if '+D' in method else {w:w for w in data.inst.scenarios})
            assert e['parent']==parent and row['method']==method
            parent = e.pop('digest')
            assert semantic_hash(e)==parent
            if kind=='request':
                task = e['task']
                assert len(task['locks'])==level
            elif kind=='response':
                log = (run/f'{pending:02}.log').read_text()
                assert f"0x{e['fingerprint'] & 0xffffffff:08x}" in log
                master = task['fixed'] is None
                if e['status']==2:
                    assert 'Optimal solution found' in log and e['gap']==0
                    assert abs(number(e['objective'])-number(e['bound']))<=1e-8
                else:
                    assert not master and e['status']==3 and 'infeasible' in log.lower()
                calls.append([pending,method,'master' if master else 'oracle',level+1,e['status'],
                              '|'.join(task['tracks']),number(e['objective']),float(number(e['runtime']))])
            elif kind=='cut':
                assert number(e['violation'])>0
                cuts += 1
            elif kind=='lock':
                level += 1
                if method=='D':
                    reference = e['locks']
                assert e['locks']==reference[:level]
                plans = {w:tuple(map(plan,e['responses'][j])) for w,j in mapping.items()}
                scores,traces = joint_objectives(data.inst,plan(e['prep']),plans,
                    on_time_floor=reference[0],backlog_ceiling=reference[1] if level>=2 else None)
                assert list(scores[:level])==list(map(number,e['locks']))
                for w,v in traces.items():
                    assert e['traces'][w]==[v.on_time,v.backlog_vehicle_days]
                    tracks.append([method,level,w,v.on_time,v.backlog_vehicle_days,str(scores[2])])
    assert records[-1]==dict(closed=True,execution_authorized=False,calls=len(calls),passed=True)
    assert pending is None and [s[0] for s in summary]==list(limits)
    assert len(calls)==len(list(run.glob('*.log')))<=678
    print(reference,summary)
    for name,header,rows in [
        ('calls','id method role level status tracks native_ticks seconds',calls),
        ('summary','method calls masters infeasible_oracles cuts solver_seconds',summary),
        ('feasible_traces','method level track OTD BD PRE',tracks)]:
        with (root/(name+'.csv')).open('w',newline='') as f:
            csv.writer(f).writerows([header.split(),*rows])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    audit()

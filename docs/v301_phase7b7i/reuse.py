"""Attribute recorded reuse, never dispatch."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[1]
rows = []
for batch,folder in [('7e-first','v301-7b7e-first'),('7e-second','v301-7b7e-second'),('7h','v301-7b7h-pilot')]:
    base = root.parent/folder
    summary = here/'7h-summary.csv' if batch=='7h' else here.parent/'v301_phase7b7e/results'/(batch+'-summary.csv')
    for item in csv.DictReader(summary.open()):
        arm = item['method']
        if arm not in ('B','BA','BScreen'):
            continue
        path = base/item['panel']/arm/'events.jsonl'
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['events_sha256']
        parents = {}
        m = 0
        events = []
        for line in path.read_text().splitlines():
            e = json.loads(line).get('event',{})
            kind = e.get('event')
            if kind=='request':
                task = e['task']
                master = task['fixed'] is None
                level = len(task['locks'])+1
                m += int(master)
            if kind=='response' and e['status']==2:
                parents[e['digest']] = m,level,master,task['tracks']
                if master:
                    current = e['digest']
            if kind=='reuse':
                src,l,is_master,tracks = parents[e['parent_response']]
                assert e['source'] in tracks and current==e['master']
                assert e['otd']>=e['target'][0] and e['bd']<=e['target'][1]
                events.append((m,level,src,l,is_master,e['source'],e['track'],e['trace']))
        assert m==int(item['masters'])
        if 'reuses' in item:
            assert len(events)==int(item['reuses'])
        cnt = Counter((r[0],r[-1]) for r in events)
        rows.append([batch,item['panel'],arm,len(events),sum(x==y for x,_,y,*_ in events),
                     sum(x!=y for _,x,_,y,*_ in events),sum(r[4] for r in events),
                     sum(r[5]!=r[6] for r in events),sum(r[0]==r[2] and r[5]!=r[6] for r in events),len(cnt),max(cnt.values(),default=0)])
with (here/'reuse.csv').open('w',newline='') as f:
    out = csv.writer(f)
    out.writerow('batch panel method hits same_round prior_level master_source different_track same_round_cross_track round_trace_pairs max_targets'.split())
    out.writerows(rows)
for batch,arm in sorted({(r[0],r[2]) for r in rows}):
    group = [r[3:] for r in rows if (r[0],r[2])==(batch,arm)]
    print(batch,arm,[sum(col) for col in zip(*group)][:-1],max(r[-1] for r in group))



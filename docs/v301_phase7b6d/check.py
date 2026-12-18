"""Replay historical standard scenario-generation requests without optimization."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src'))
from prefab_v301.benchmark_c import load
from prefab_v301.bom_cuts import Resources, separate, ceil
from prefab_v301.verification import replay

if not __debug__:
    raise RuntimeError('Assertions required')

for m in range(2, 1002):
    for h in (1, 2):
        groups = {(0, ceil(2,h)):1, (2*m-1,1):1}
        args = (('w',2*m-1,'r',h),2,ceil(2,h),(),groups,1,m+1,{})
        assert separate(*args, False) is None
        if h == 1:
            assert separate(*args, True).violation(1,m+1,{}) == 1
print('1000 strict prefix witnesses passed')

cuts = Counter()
total = Counter()
for line in (ROOT/'docs/v301_phase7b6/raw_sha256.txt').read_text().splitlines():
    sha, name = line.split(maxsplit=1)
    if not name.endswith('/events.jsonl'):
        continue
    raw = (ROOT.parent/'v301-7b6-local'/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == sha
    panel, method, _ = name.split('/')
    counts = Counter()
    if method == 'G':
        network, size = panel.split('-R')
        inst = load(network,int(size)).inst
        rows = Resources(inst)
    for record in raw.splitlines():
        event = json.loads(record).get('event',{})
        if event.get('event') == 'cut':
            cuts[tuple(event['cut']['source'][4:6])] += 1
        if method != 'G':
            continue
        if event.get('event') == 'request':
            task = event['task']
        if event.get('event') != 'response' or task['fixed'] is None:
            continue
        starts = {tuple(k):v for k,v in task['fixed']}
        state = replay(inst,'PRE',starts,{}).terminal
        w, = task['tracks']
        arg = (w,*task['target'],state)
        single = rows.first(*arg)
        joint = rows.first(*arg,joint=True)
        status = event['status']
        assert status in (2,3) and (not (single or joint) or status == 3)
        counts['requests'] += 1
        counts['infeasible'] += int(status == 3)
        counts['single'] += int(bool(single))
        counts['joint'] += int(bool(joint))
        counts['extra'] += int(bool(joint and not single))
    if method == 'G':
        print(panel,dict(counts))
        total.update(counts)
print('TOTAL',dict(total),'logged cuts',cuts)

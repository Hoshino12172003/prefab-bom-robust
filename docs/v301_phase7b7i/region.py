"""Offline fixed-trace region test on 7H B locks. Run reuse.py first."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json
import sys
import csv
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v301_phase7b7h'))
import pilot
from prefab_v301 import verification as v
from prefab_v301.adapter import InputError


def decode(pairs):
    return {tuple(k):n for k,n in pairs}


def region(i,w,plan,x):
    low,high,node = Counter(),Counter(),Counter()
    original = v._check_stock

    def observe(inst,stock):
        original(inst,stock)
        sums = Counter()
        for s,n in stock.items():
            sums[s[0]] += n
        for s in i.terminal.allowed:
            low[s] = max(low[s],x.get(s,0)-stock.get(s,0))
            high[s] = max(high[s],stock.get(s,0)-x.get(s,0))
        for s,n in x.items():
            sums[s[0]] -= n
        for k,n in sums.items():
            node[k] = max(node[k],n)

    with patch.object(v,'_check_stock',observe):
        v.replay(i,'POST',*plan,scenario=w,protection=x)
    load = Counter()
    for (t,a),n in plan[0].items():
        for r,u in i.activities[a].uses:
            load[r,t] += n*u
    def accepts(y,j):
        totals = Counter()
        for s,n in y.items():
            totals[s[0]] += n
        return (all(low[s]<=y.get(s,0)<=i.state_caps[s]-high[s] for s in i.terminal.allowed)
                and all(totals[k]+node[k]<=i.node_caps[k] for k in i.nodes)
                and all(n<=i.scenarios[j].post_caps[r][t] for (r,t),n in load.items()))
    return accepts


with (here/'region.csv').open('w',newline='') as out:
    writer = csv.writer(out)
    writer.writerow(['panel','traces','pairs','different_stock','accepted','rejected','mismatch'])
    for row in pilot.design()['panels']:
        i = pilot.load(row).inst
        events = (json.loads(s).get('event',{}) for s in (pilot.OUT/row['name']/'B/events.jsonl').read_text().splitlines())
        locks = [e for e in events if e.get('event')=='lock']
        assert len(locks)==3
        stocks = [v.replay(i,'PRE',decode(e['prep']),{}).terminal for e in locks]
        ok = changed = total = traces = 0
        scenarios = sorted(i.scenarios)
        for x,e in zip(stocks,locks):
            for w,flow in e['responses'].items():
                plan = tuple(map(decode,flow))
                accepts = region(i,w,plan,x)
                traces += 1
                for k,y in enumerate(stocks):
                    j = scenarios[(scenarios.index(w)+k+1)%len(scenarios)]
                    try:
                        v.replay(i,'POST',*plan,scenario=j,protection=y)
                        valid = True
                    except InputError:
                        valid = False
                    assert valid==accepts(y,j)
                    ok += valid
                    changed += x!=y
                    total += 1
        writer.writerow([row['name'],traces,total,changed,ok,total-ok,0])
        print(row['name'],traces,total,changed,ok,total-ok)

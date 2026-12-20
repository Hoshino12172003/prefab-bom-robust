"""Offline projection on frozen 7D synthetic panels only. No solver."""
import csv
import json
import sys
from collections import Counter
from fractions import Fraction as F
from functools import cache
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = HERE.parent/'v301_phase7b7d'
sys.path.insert(0, str(D))
from panels import panel
from prefab_v301.bom_cuts import Resources, ceil


def requirements(i):
    rows = Resources(i)
    best = {}
    for t,r,h,E,end,credit,groups in rows.rows:
        if not credit or max(v for d,v in groups)!=1:
            continue
        cap,w = min((sum(sc.post_caps[r][:end]),w) for w,sc in i.scenarios.items())
        a = ceil(E-cap,h)-rows.demand
        if credit not in best or a>best[credit][0]:
            best[credit] = a,w,r,t,h
    return rows.demand, [(a,w,r,t,h,dict(c)) for c,(a,w,r,t,h) in best.items()]


def efforts(i):
    assert not i.history and not i.opening_lots and not i.pre_totals
    prod = {a.outputs[0][0]:a for a in i.activities.values()}

    @cache
    def expand(s):
        a = prod[s]
        assert a.pre_cost is not None and a.pre_cost>=0
        e = Counter(dict(a.uses))
        e['$'] = a.pre_cost
        for child,n in a.inputs:
            for r,v in expand(child).items():
                e[r] += n*v
        return e

    stocks = sorted(i.terminal.allowed)
    caps = {r:sum(v) for r,v in i.pre_caps.items()}
    caps['$'] = i.budget
    return {r:(cap,{s:expand(s)[r] for s in stocks}) for r,cap in caps.items()}


def project(rows,cap,e):
    c = Counter()
    for row in rows:
        c.update(row[-1])
    # Maximum credits per PRE unit. A free source invalidates this projection.
    if any(not e[s] for s in c):
        return None
    rate = max(F(v,e[s]) for s,v in c.items())
    return (int(cap*rate)-sum(row[0] for row in rows))//len(rows)


def overlap_cut(left,right,cap,e):
    # One occurrence of each state is charged to PRE, extra credits stay explicit.
    support = left.keys() | right.keys()
    rate = max(F(max(left.get(s,0),right.get(s,0)),e[s]) for s in support)
    return int(rate*cap),{s:min(left.get(s,0),right.get(s,0)) for s in support}


def audit(i):
    Q,rows = requirements(i)
    units = efforts(i)
    single = pair = Q
    witness = ''
    required = set()
    for n in (1,2):
        for group in combinations(rows,n):
            if n==2 and group[0][1]==group[1][1]:
                continue
            for r,(cap,e) in units.items():
                bound = project(group,cap,e)
                if bound is None:
                    continue
                if n==2:
                    left,right = group
                    rhs,coef = overlap_cut(left[-1],right[-1],cap,e)
                    need = 2*single+left[0]+right[0]-rhs
                    if need>0 and any(coef.values()):
                        required.add((tuple(sorted((s,v) for s,v in coef.items() if v)),need))
                if n==1:
                    single = min(single,bound)
                elif bound<pair:
                    pair = bound
                    witness = str((r,[row[:-1] for row in group]))
    return i.experiment_id,Q,len(rows),single,pair,min(single,pair),max(0,single-pair),len(required),witness


if __name__=='__main__':
    ids = {x['name']:x['input'] for x in json.loads((D/'panels.json').read_text())['panels']}
    with (HERE/'screen.csv').open('w',newline='') as f:
        out = csv.writer(f)
        out.writerow('panel,Q,profiles,single,pair,combined,improvement,conditional_rows,pair_source'.split(','))
        for size in 'SML':
            for rep in (1,2,3):
                for multi in (False,True):
                    data = panel(size,rep,multi)
                    assert data.identity()==ids[data.inst.experiment_id]
                    row = audit(data.inst)
                    out.writerow(row)
                    print(row[:8])

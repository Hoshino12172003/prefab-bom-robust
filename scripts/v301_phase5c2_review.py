"""Independent threshold, schedule and candidate checks, no optimizer."""
from collections import Counter
from itertools import product
from math import inf
import json
import numpy as np

from scripts.v301_phase5c1 import (CUTS, PLAN, POLICIES, configuration, data_at, ROOT,
                                   choices, vectors)
from prefab_v301.adapter import require

DOC = ROOT/"docs/v301_phase5c2"
OUT = ROOT/"experiments/results/v301_phase5c2"


def intervals():
    checked = separate = 0
    for n in range(31):
        g,a,b = np.array(list(vectors(n))).T
        mixed = (g>0)&(a+b>0)
        for x,y in [(20,28),(16,16),(24,16),(32,16),(40,16)]:
            cost = x*g+y*(a+b)
            axis = np.unique(cost)
            for k in range(36):
                service = np.minimum(a,b)+np.minimum(g,k)
                curves = []
                for mask in [mixed,~mixed]:
                    line = np.full(axis[-1]+1,-1)
                    np.maximum.at(line,cost[mask],service[mask])
                    curves.append(np.maximum.accumulate(line)[axis])
                union = np.zeros_like(axis,dtype=bool)
                for d in range(31):
                    if d<=n and d+max(0,d-k)<=n:
                        lo,hi = max(0,2*d-n),min(k,d)
                        lower = min(2*y*d+(x-2*y)*i for i in (lo,hi))
                        upper = min(x*d if d<=k else inf,2*y*d if 2*d<=n else inf)
                        union |= (axis>=lower)&(axis<upper)
                    require(np.array_equal(union,np.minimum(d,curves[0])>np.minimum(d,curves[1])),
                            "interval mismatch")
                    separate += int(np.count_nonzero(union & ~np.r_[False,union[:-1]])>1)
                    checked += 1
    return dict(panels=checked,disconnected=separate,mismatches=0)


def review():
    cfg = json.loads(PLAN.read_bytes())
    require(cfg==configuration(),"candidate changed")
    # All possible complete unit paths (-4..-1); waits include terminal holding.
    costs = {length:{(20 if length==2 else 28)-start-length
                     for start in range(-4,1-length)} for length in (2,3)}
    levels = {sum(path) for n in range(5) for path in product(costs[2]|costs[3],repeat=n)}
    require(len(levels)==69 and sorted({20*g+28*m for g in range(5) for m in range(5-g)})==CUTS,"costs")
    ids = set(product(range(5),POLICIES,CUTS+[128]))
    counts = Counter()
    direct = {}
    for row in cfg["combinations"]:
        k,p,t = row["k"],row["policy"],row["budget_ticks"]
        ids.remove((k,p,t))
        score,_ = choices(k,p,t)
        expected = ("EXACT_HISTORY" if t==128 else "PROVED_INFEASIBLE" if p=="P3" and t<48 else
                    "ONLY_ZERO" if t<(28 if p=="P2" else 20) else
                    "NESTED_CERTIFICATE" if (k,p,score) in direct else "DIRECT")
        require(row["action"]==expected and (score is None)==(expected=="PROVED_INFEASIBLE"),"class")
        if expected=="NESTED_CERTIFICATE":
            require(direct[k,p,score]==row["parent"] and score[2]<=t,"parent")
        elif expected in ("EXACT_HISTORY","DIRECT"):
            direct[k,p,score]=row["id"]
        counts[expected]+=1
    require(not ids and counts["DIRECT"]==62 and len(cfg["calls"])==186,"coverage")
    return dict(counts=counts,levels=sorted(levels),cuts=CUTS,intervals=intervals())

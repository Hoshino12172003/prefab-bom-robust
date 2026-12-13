"""Generate the disabled Phase 5C-2 plan. No optimizer or dispatch."""
from dataclasses import replace
import csv
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from prefab_v301.adapter import ROOT, require
from prefab_v301.direct_preflight import semantic_hash
from prefab_v301.mechanism.inputs import restricted
from scripts.v301_phase5c1_math import audit, minimum, values, vectors

DOC = ROOT/"docs/v301_phase5c1"
HISTORY = ROOT/"docs/v301_phase5b"
PLAN = ROOT/"experiments/configs/v301_phase5c2_candidate.json"
POLICIES = ("P1","P2","P3","OPEN")
CUTS = sorted({20*g+28*(a+b) for g,a,b in vectors(4)})
BASE = "7cb22b81ead65b93f22938f26d569dcb0c714fd9"


def data_at(k,p,ticks):
    require(type(ticks) is int and ticks in CUTS+[128] and p in POLICIES,"grid")
    data = restricted(k,p)
    if ticks==128:
        return data
    i = data.inst
    budget = Fraction(ticks,16)
    return replace(data,inst=replace(i,budget=budget,settings=dict(i.settings,budget=budget),
                   experiment_id=f"{i.experiment_id}_B16_{ticks}",
                   experiment_sha256=semantic_hash([i.experiment_sha256,"budget_ticks",ticks])))


def choices(k,p,ticks):
    rows = []
    for g,a,b in vectors(4):
        m = a+b
        n = g+m
        fee = 20*g+28*m
        if fee>ticks or (p=="P1" and m) or (p=="P2" and g) or (p=="P3" and not g*m):
            continue
        z = min(g,k)+min(a,b)
        rows.append(((-z,48-5*n-z,fee),(g,a,b)))
    if not rows:
        return None,[]
    best = min(key for key,_ in rows)
    return best,[s for key,s in rows if key==best]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def historical():
    data = json.loads((HISTORY/"execution.json").read_bytes())
    for line in (HISTORY/"SHA256SUMS.txt").read_text().splitlines():
        require(digest(ROOT/line[66:])==line[:64],"archive drift")
    require(all(digest(ROOT/f)==h for f,h in data["sources"].items()),"source drift")
    out = ROOT/"experiments/results/v301_phase5b"
    closed = json.loads((out/"closed.json").read_bytes())
    require(closed["certified"]==closed["used"]==60 and closed["execution_authorized"] is False,"history")
    history = {}
    for n,c in enumerate(data["calls"],1):
        k,p = c["k"],c["domain"]
        path = out/f"{n}.certified.json"
        rec = json.loads(path.read_bytes())
        require(c["input"]==data_at(k,p,128).identity() and rec["id"]==c["id"],"input identity")
        history.setdefault((k,p),[]).append((rec["proof"]["raw"],digest(path)))
    return history


def configuration():
    history = historical()
    combos,calls = [],[]
    for k,p in product(range(5),POLICIES):
        source = None
        for budget in reversed(CUTS+[128]):
            identity = data_at(k,p,budget).identity()
            key = f"K{k}-{p}-B{budget}"
            row = dict(id=key,k=k,policy=p,budget_ticks=budget,input_sha256=identity)
            predicted,_ = choices(k,p,budget)
            if budget==128:
                hist = history[k,p]
                require(tuple(x for x,h in hist)==(-predicted[0],*predicted[1:]),"B8 comparison")
                row.update(action="EXACT_HISTORY",proofs=[h for x,h in hist])
                source,fee = key,hist[-1][0]
            elif predicted is None:
                require(p=="P3" and budget<48,"unexpected infeasibility")
                row.update(action="PROVED_INFEASIBLE")
            elif budget<(28 if p=="P2" else 20):
                require(predicted==(0,48,0),"zero-only certificate")
                row.update(action="ONLY_ZERO")
            elif budget>=fee:
                row.update(action="NESTED_CERTIFICATE",parent=source)
            else:
                row.update(action="DIRECT")
                for j in (1,2,3):
                    calls.append(dict(id=f"{key}-L{j}",instance=key,level=j,
                                      predecessor=None if j==1 else calls[-1]["id"]))
                source,fee = key,predicted[2]
            combos.append(row)
    sources = [Path(__file__),Path(__file__).with_name("v301_phase5c1_math.py"),
               HISTORY/"execution.json",HISTORY/"SHA256SUMS.txt",DOC/"protocol.md"]
    return dict(execution_authorized=False,base=BASE,scale=16,clock="START",mode="ADAPTIVE_USE",
                sources={f.relative_to(ROOT).as_posix():digest(f) for f in sources},
                combinations=combos,calls=calls,ceiling=len(calls),auxiliary=[])


def tables():
    minimums,partitions,intervals = [],[],[]
    for k in range(5):
        for q in range(5):
            r = minimum(4,4,k,q,20,28)
            minimums.append([k,q,"INFEASIBLE" if r is None else r[0]/16,
                             "" if r is None else r[1],"" if r is None else q-r[1]])
        for j,t in enumerate(CUTS):
            scores = {p:choices(k,p,t)[0] for p in POLICIES}
            ref = values(4,4,k,t,20,28)
            require(tuple(None if s is None else -s[0] for s in scores.values())==ref,"prediction")
            best,stocks = choices(k,"OPEN",t)
            winners = ["|".join(p for p,s in scores.items() if p!="OPEN" and s and s[:l]==best[:l])
                       for l in (1,2,3)]
            pure = max(ref[:2])
            end = CUTS[j+1]/16 if j+1<len(CUTS) else "inf"
            partitions.append([k,t/16,end,*["INFEASIBLE" if z is None else z for z in ref],
                               "NA" if ref[2] is None else ref[2]-pure,ref[3]-pure,
                               *winners,best[1],best[2]/16,json.dumps(stocks)])
        wins = [r for r in partitions if r[0]==k and r[8]>0]
        if not wins:
            intervals.append([k,"NONE","NONE"])
        for row in wins:
            if intervals and intervals[-1][0]==k and intervals[-1][2]==row[1]:
                intervals[-1][2]=row[2]
            else:
                intervals.append(row[:3])
    for name,headers,rows in [
        ("minimum","k q Bmin G A_and_B_each",minimums),
        ("intervals","k lower_inclusive upper_exclusive",intervals),
        ("regions","k lower_inclusive upper_exclusive P1 P2 P3 OPEN delta_mix delta_open L1 L12 L123 BD PRE final_vectors",partitions)]:
        with (DOC/(name+".csv")).open("x",newline="",encoding="utf8") as f:
            writer = csv.writer(f,lineterminator="\n")
            writer.writerow(["basis",*headers.split()])
            writer.writerows(["Analytical prediction",*r] for r in rows)


if __name__=="__main__":
    for file,body in [(DOC/"enumeration.json",audit()),(PLAN,configuration())]:
        with file.open("x",encoding="utf8",newline="\n") as f:
            json.dump(body,f,indent=2)
            f.write("\n")
    tables()

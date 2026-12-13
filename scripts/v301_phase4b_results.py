"""Read-only reconciliation of sealed result folders. No model construction."""
import csv
import json
import re
from fractions import Fraction

from scripts import v301_phase4a as g1

ROOT = g1.ROOT
DOC = ROOT/"docs/v301_phase4b"


def read(path):
    return json.loads(path.read_bytes())


def reconcile(module, calls, offset):
    folder = module.OUT
    state = read(folder/"closed.json")
    assert state["state"] == "COMPLETE" and state["execution_authorized"] is False
    assert state["certified"] == state["used"] == len(calls) and state["remaining"] == 0
    assert len(list(folder.glob("*.reserved.json"))) == len(list(folder.glob("*.log"))) == len(calls)
    prev = None
    rows = []
    for n,c in enumerate(calls,1):
        a,b,z = [read(folder/f"{n}.{s}.json") for s in ("reserved","returned","certified")]
        r = z["record"]
        assert a["previous"] == prev and a["authorization"] == g1.sha(module.DOC/"authorization.json")
        assert a["call"] == b["call"] == z["call"] == r["call"] == c["call_sha256"]
        assert a["matrix"] == c["matrix_sha256"] and a["instance"] == c["fixture_id"]
        prev = g1.sha(folder/f"{n}.certified.json")
        for key,ext in [("reserved","reserved.json"),("returned","returned.json"),("raw_log","log"),("solution","sol")]:
            assert g1.sha(folder/f"{n}.{ext}") == z[key]
        log = (folder/f"{n}.log").read_text()
        assert log.count("Optimal solution found")==1 and b["Status"]==2 and b["SolCount"]>0
        best = re.search(r"Best objective (\S+), best bound (\S+),",log)
        sol = (folder/f"{n}.sol").read_text().splitlines()
        assert float(sol[1].split()[-1])==float(best[1])==b["ObjVal"]==float(best[2])==b["ObjBoundC"]==b["ObjBound"]
        assert [float(x.split()[1]) for x in sol[2:]] == list(map(g1.rational,r["evidence"]["values"]))
        assert not r["simulated"] and not b["absolute_gap"] and not b["MIPGap"]
        assert max(b["ConstrVio"],b["BoundVio"])<=1e-8 and b["IntVio"]<=1e-9
        idx=(offset+n-1)//3
        f=g1.frozen()["fixtures"][idx]["full_input"]
        replay=module.independent(f,r)
        assert json.loads(json.dumps(replay))==z["independent"]
        j=c["stage"]
        expected=read(g1.CERT)["references"][c["fixture_id"]]["adopted"]
        assert a["locks"]==[expected[f"z{s}"] for s in range(1,j)]
        scale=16 if j==3 else 1
        val=Fraction(b["ObjVal"])/scale
        assert val==g1.rational(expected[f"z{j}"])==Fraction(replay["levels"][j-1])==g1.rational(c["expected"])
        rows.append([offset+n,c["fixture_id"],c["clock"],j,str(val),float(val),b["ObjBoundC"]/scale,
                     replay["levels"][j-1],0,b["MIPGap"],b["absolute_gap"],b["Runtime"],b["ConstrVio"],
                     b["BoundVio"],b["IntVio"],"PASS"])
    return rows


def accept_g1():
    lines=(g1.DOC/"SHA256SUMS.txt").read_text().splitlines()
    assert len(lines)==43 and all(g1.sha(ROOT/l[66:])==l[:64] for l in lines)
    rows=reconcile(g1,g1.inputs()[1],0)
    for n,stock,fee in [(3,[0,1,1],1),(6,[2,0,0],0)]:
        a=read(g1.OUT/f"{n}.certified.json")["independent"]
        assert a["inventory_T"]==stock and Fraction(a["costs"].get("MAKE",0))==fee
        assert Fraction(a["costs"]["BUY"])==2 and Fraction(a["costs"]["SHIP"])==Fraction(1,2)
        assert Fraction(a["costs"]["HOLD"])==0
    return rows


def tables():
    from scripts import v301_phase4b as g2
    b=reconcile(g2,g2.inputs()[1],6)
    a=accept_g1()
    for name,rows in [("all18",a+b),("g2",b)]:
        with (DOC/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n")
            w.writerow("index fixture clock level certificate optimum bound replay delta gap abs_gap_raw seconds constraint bound_violation integer_violation status".split())
            w.writerows(rows)
    with (DOC/"clock.csv").open("x",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow("fixture phase_or_scenario slot cap used spare starts receipts G_unit_days all_unit_days delivery_A pre_cost".split())
        for n in (3,6,9,12):
            r=read(g2.OUT/f"{n}.certified.json")["independent"]
            for scenario,events in r["calendar"].items():
                for day in events:
                    w.writerow([b[n-1][1],scenario,*day,r["hold"][scenario]["G"],r["hold"][scenario]["all"],
                                r["dates"].get(scenario,{}).get("A"),r["levels"][2]])


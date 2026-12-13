"""Read-only reconciliation of archived solutions. Rebuild matrices without solving."""
import csv
from fractions import Fraction
import json

import gurobipy as gp
from prefab_v301.adapter import require
from scripts.v301_phase5b import (DOC, OUT, FORMAL, AUTH, DOM, sha, build, restricted,
                                  matrix, certify, certificate)


def table(name, rows):
    with (DOC/(name+".csv")).open("w",encoding="utf8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read(name):
    return json.loads((OUT/name).read_bytes())


def results():
    closed = read("closed.json")
    require(closed["used"]==closed["certified"]==60 and closed["execution_authorized"] is False,"closure")
    m = json.loads(FORMAL.read_bytes())
    previous = None
    ledger,comparison,policies,stock,flows = [],[],[],[],[]
    with gp.Env(params={"OutputFlag":0}) as env:
        for index in range(0,60,3):
            group = m["calls"][index:index+3]
            k,p = group[0]["k"],group[0]["domain"]
            label = dict(k=k,policy=p)
            data = restricted(k,p)
            d = build(data,env)
            objectives = []
            for j,c in enumerate(group):
                n = index+j+1
                record,receipt,stats = [read(f"{n}.{suffix}.json") for suffix in ("certified","reserved","returned")]
                snap = matrix(d)
                require(record["id"]==receipt["call"]==c["id"] and c["identity"]==d.identity
                        and receipt["matrix"]==snap[3] and receipt["previous"]==previous
                        and receipt["authorization"]==sha(AUTH) and receipt["manifest"]==sha(FORMAL)
                        and receipt["locks"]==objectives and all(sha(OUT/f"{n}.{ext}")==h
                        for ext,h in record["hashes"].items()),"chain")
                previous = sha(OUT/f"{n}.certified.json")
                saved = dict(line.split() for line in (OUT/f"{n}.sol").read_text().splitlines()
                             if line and not line.startswith("#"))
                require(len(saved)==len(d.v) and all(abs(float(saved[v.VarName])-x)<=1e-9
                        for v,x in zip(d.v.values(),stats["X"])),"solution")
                proof = certify(d,snap,stats,j,k,p)
                require(json.loads(json.dumps(proof))==record["proof"],"replay")
                objectives.append(proof["raw"])
                ledger.append(dict(number=n,id=c["id"],**label,stage=j+1,status="OPTIMAL",
                    objective=proof["raw"]/proof["scale"],scale=proof["scale"],
                    **{a:stats[a] for a in ("ObjVal","ObjBound","ObjBoundC","absolute_gap","MIPGap",
                        "Runtime","IntVio","BoundVio","ConstrVio")},integer_replay_residual=0,
                    matrix=snap[3],certificate=previous))
                if j==0:
                    expected = certificate(k,p)[0]
                    comparison.append(dict(**label,analytical=expected,certified=proof["raw"],
                        replay=proof["replay"][0],delta=proof["raw"]-expected,result="PASS"))
                if j<2:
                    d._advance(proof["raw"])
            d.model.dispose()
            z,b,ticks = objectives
            cost = ticks/16
            policies.append(dict(**label,OTD=z,BD=b,PRE=cost))
            a = proof["actions"]
            amounts = {kind:sum(q for _,w,t,op,q in a if w=="PRE" and op.startswith(kind))
                       for kind in ("BUY","SHIP","MAKE")}
            g,ma,mb = proof["stock"]
            stock.append(dict(**label,location="T",G=g,M_A=ma,M_B=mb,**amounts,
                              held_unit_days=proof["hold"],**{kind:float(Fraction(proof["fees"][kind]))
                              for kind in ("purchase","processing","transport","holding")},
                              cost=cost,budget_share=cost/8))
            for w,(otd,bd,left) in proof["scenarios"].items():
                acts = [(t,op,q) for typ,s,t,op,q in a if typ=="x" and s==w]
                deliveries = [(t,op,q) for typ,s,t,op,q in a if typ=="y" and s==w]
                caps = data.inst.scenarios[w].post_caps
                use = {r:[sum(q*dict(data.inst.activities[op].uses).get(r,0)
                          for t,op,q in acts if t==day) for day in range(8)] for r in caps}
                flows.append(dict(**label,scenario=w,OTD=otd,BD=bd,terminal_unfilled=left,
                    delivered=sum(q for t,o,q in deliveries),deliveries=json.dumps(deliveries),
                    post_processing=sum(use["PROC"]),day0_processing=use["PROC"][0],
                    usage=json.dumps(use),capacity=json.dumps(caps),basis=proof["scenario_label"]))
    gains,ties = [],[]
    for k in range(5):
        scores = {r["policy"]:(-r["OTD"],r["BD"],r["PRE"]) for r in policies if r["k"]==k}
        pure = max(-scores[p][0] for p in DOM[:2])
        gains.append(dict(k=k,best_pure=pure,delta_mix=-scores["P3"][0]-pure,
                          delta_open=-scores["OPEN"][0]-pure))
        winners = {}
        for level in (1,2,3):
            best = min(scores[p][:level] for p in DOM[:3])
            require(best==scores["OPEN"][:level],"envelope")
            winners[f"L{level}"] = " + ".join(p for p in DOM[:3] if scores[p][:level]==best)
        ties.append(dict(k=k,**winners))
    for file,rows in zip(("ledger","table1","table2","table3","table4","table5","scenario_flows"),
                         (ledger,comparison,policies,stock,gains,ties,flows)):
        table(file,rows)
    print(len(ledger),len(comparison),len(flows),sum(r["Runtime"] for r in ledger))


if __name__=="__main__":
    results()

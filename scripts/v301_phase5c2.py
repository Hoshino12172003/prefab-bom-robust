"""One scoped execution. No retries, inferred locks, or additional solver calls."""
import json
from pathlib import Path
import subprocess
import traceback

import gurobipy as gp
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.v301_phase4b import sha, stamp, save
from prefab_v301.adapter import ROOT, require
from prefab_v301.direct_check import matrix, check, witness
from prefab_v301.mechanism.models import build
from prefab_v301.mechanism.costs import account
from scripts.v301_phase5c2_review import DOC, OUT, PLAN, review, choices, data_at
from scripts import v301_phase5b as old

BASE = "f8bf4aef4b3d6609eebd5168f2644e4346daeee9"
BRANCH = "codex/v301-phase5c2-budget-capacity-exact"
FORMAL = DOC/"execution.json"
AUTH = DOC/"authorization.json"
EXTRA = ["K1-P3-B76","K1-P2-B112","K2-P3-B96","K1-P3-B96"]


def instance(row):
    return data_at(row["k"],row["policy"],row["budget_ticks"])


def scope():
    rows = json.loads(PLAN.read_bytes())["combinations"]
    require({r["id"] for r in rows if r["action"]=="NESTED_CERTIFICATE" and r["id"] in EXTRA}==set(EXTRA),"extras")
    for row in rows:
        if row["id"] in EXTRA:
            row.pop("parent")
            row["action"]="DIRECT"
    return rows


def freeze():
    report = review()
    rows = scope()
    calls = []
    historical = json.loads(old.FORMAL.read_bytes())
    hashes = historical["sources"].copy()
    for f in (Path(__file__),ROOT/"scripts/v301_phase5c2_review.py",ROOT/"scripts/v301_phase5c2_results.py",
              PLAN,old.FORMAL,ROOT/"scripts/v301_phase5c1.py",ROOT/"scripts/v301_phase5c1_math.py",
              DOC/"protocol.md",DOC/"tests.txt",ROOT/"tests/test_v301_phase5c2.py"):
        hashes[f.relative_to(ROOT).as_posix()] = sha(f)
    with gp.Env(params={"OutputFlag":0}) as env:
        for r in rows:
            if r["action"]!="DIRECT":
                continue
            d = build(instance(r),env)
            key = matrix(d)[3]
            require(d.data.identity()==r["input_sha256"],"identity")
            for j in range(3):
                calls.append(dict(id=r["id"]+f"-L{j+1}",initial_matrix=key,identity=d.identity,
                                  input=d.data.identity(),domain=r["policy"],k=r["k"],budget_ticks=r["budget_ticks"],
                                  instance=r["id"],level=j+1,objective=d.data.inst.objectives[j],
                                  rhs={w:s.rhs_sha256 for w,s in d.data.inst.scenarios.items()}))
            d.model.dispose()
    require(len(calls)==198 and list(gp.gurobi.version())==historical["version"],"panel")
    save(FORMAL,dict(baseline=BASE,branch=BRANCH,version=gp.gurobi.version(),params=historical["params"],
                     review=report,extra=EXTRA,combinations=rows,sources=hashes,calls=calls,limit=198))


def gate():
    git = lambda *a:subprocess.check_output(["git",*a],text=True).strip()
    require(git("rev-parse","HEAD")==BASE and git("branch","--show-current")==BRANCH
            and not git("status","--porcelain","-uno"),"checkout")
    seal = json.loads((DOC/"seal.json").read_bytes())
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(seal["public"])).verify(
        bytes.fromhex(seal["signature"]),AUTH.read_bytes())
    a,m = json.loads(AUTH.read_bytes()),json.loads(FORMAL.read_bytes())
    require(a["manifest"]==sha(FORMAL) and a["execution_authorized"] is True and a["limit"]==198
            and m["version"]==list(gp.gurobi.version()) and len(m["calls"])==198
            and all(sha(ROOT/p)==h for p,h in m["sources"].items()),"seal drift")
    return m


def reserve(folder,n,row):
    require(1<=n<=198 and not (folder/"closed.json").exists() and
            len(list(folder.glob("*.reserved.json")))==n-1,"quota")
    if n>1:
        require(sha(folder/f"{n-1}.certified.json")==row["previous"],"prior proof")
    save(folder/f"{n}.reserved.json",row)


def certify(d,snap,stats,j,k,p):
    require(stats["Status"]==gp.GRB.OPTIMAL and stats["SolCount"]>0 and stats["MIPGap"]==0
            and stats["IntVio"]<=1e-9 and max(stats["BoundVio"],stats["ConstrVio"])<=1e-8,
            "numerical status")
    vals = [round(x) for x in stats["X"]]
    require(all(abs(x-v)<=1e-9 for x,v in zip(stats["X"],vals)),"integer")
    sol = dict(zip(d.v,vals))
    def actions(kind,w):
        return {key[2:]:v for key,v in sol.items() if key[:2]==(kind,w) and v}
    recourse = {w:(actions("x",w),actions("y",w)) for w in d.data.inst.scenarios}
    prep = actions("x","PRE")
    replay,levels,traces = witness(d.data,prep,recourse)
    require(all(replay.get(key,0)==v for key,v in sol.items() if len(key)==4),"event replay")
    require(j==len(d.locks) and sol["z",]==levels[0] and (j==0 or sol["b",]==levels[1]),"locks")
    raw = check(d,snap,vals,levels)
    require(all(abs(stats[field]-raw)<=1e-8 for field in ("ObjVal","ObjBound","ObjBoundC")),
            "objective/bound")
    fees = account(d,sol)["PRE"]
    require(fees["total"]==levels[2],"cost")
    score,_ = choices(k,p,int(16*d.data.inst.budget))
    expected = (-score[0],*score[1:])
    require((levels[0],levels[1],int(16*levels[2]))[:j+1]==expected[:j+1],"projection mismatch")
    return dict(raw=raw,scale=d.scale if j==2 else 1,exact_residual=0,
                replay=[levels[0],levels[1],str(levels[2])],independent_ticks=expected,
                fees={key:str(v) for key,v in fees.items()},
                stock=[sol["I","PRE",0,("T",a)] for a in ("G","M_A","M_B")],
                actions=[[*key,v] for key,v in sol.items() if key[0] in ("x","y") and v],
                hold=sum(v for key,v in sol.items() if key[:2]==("I","PRE") and key[2]<0),
                scenario_label="JOINT_TRACE_NOT_EXACT_Q",
                scenarios={w:[t.on_time,t.backlog_vehicle_days,t.terminal_unfilled] for w,t in traces.items()})


def run():
    m = gate()
    auth,seal = sha(AUTH),sha(FORMAL)
    OUT.mkdir(parents=True,exist_ok=False)
    state,previous = "STOPPED",None
    try:
        save(OUT/"activated.json",dict(start=stamp(),authorization=auth,manifest=seal))
        with gp.Env(params={"OutputFlag":0}) as env:
            for index in range(0,198,3):
                first = m["calls"][index]
                k,p = first["k"],first["domain"]
                d = build(data_at(k,p,first["budget_ticks"]),env)
                model = d.model
                try:
                    for param,value in m["params"].items():
                        model.setParam(param,value)
                    for j in range(3):
                        n = index+j+1
                        c = m["calls"][n-1]
                        snap = matrix(d)
                        require(sha(AUTH)==auth and sha(FORMAL)==seal and all(sha(ROOT/f)==h for f,h in m["sources"].items()) and
                                c["id"]==first["instance"]+f"-L{j+1}" and c["identity"]==d.identity
                                and c["input"]==d.data.identity() and len(d.locks)==j
                                and (j or snap[3]==c["initial_matrix"]) and model.NumStart==0
                                and all(getattr(model.Params,a)==v for a,v in m["params"].items()),"identity drift")
                        log,sol = OUT/f"{n}.log",OUT/f"{n}.sol"
                        model.Params.LogToConsole=0
                        model.Params.LogFile=str(log)
                        model.Params.OutputFlag=1
                        reserve(OUT,n,dict(call=c["id"],manifest=seal,authorization=auth,previous=previous,
                                           locks=d.locks,matrix=snap[3],start=stamp(),remaining=198-n))
                        try:
                            model.optimize()
                        except BaseException:
                            save(OUT/f"{n}.returned.json",dict(error=traceback.format_exc(),end=stamp()))
                            raise
                        finally:
                            model.Params.OutputFlag=0
                            model.Params.LogFile=""
                        stats = {a:getattr(model,a) for a in ("Status","SolCount","Runtime","Work","NodeCount")}
                        stats["end"]=stamp()
                        if model.SolCount:
                            stats.update({a:getattr(model,a) for a in
                                          ("ObjVal","ObjBound","ObjBoundC","MIPGap","IntVio","BoundVio","ConstrVio")})
                            stats.update(X=model.getAttr("X"),absolute_gap=abs(model.ObjVal-model.ObjBoundC))
                            model.write(str(sol))
                        save(OUT/f"{n}.returned.json",stats)
                        require(log.stat().st_size and sol.stat().st_size,"raw artifacts")
                        proof = certify(d,snap,stats,j,k,p)
                        path = OUT/f"{n}.certified.json"
                        save(path,dict(id=c["id"],proof=proof,hashes={ext:sha(OUT/f"{n}.{ext}") for ext in
                                      ("log","sol","reserved.json","returned.json")}))
                        previous = sha(path)
                        print(n,c["id"],proof["raw"],flush=True)
                        if j<2:
                            d._advance(proof["raw"])
                finally:
                    model.dispose()
        state="COMPLETE"
    except BaseException:
        save(OUT/"failure.json",dict(error=traceback.format_exc()))
        raise
    finally:
        save(OUT/"closed.json",dict(state=state,execution_authorized=False,closed=stamp(),
                                    used=len(list(OUT.glob("*.reserved.json"))),
                                    certified=len(list(OUT.glob("*.certified.json")))))


if __name__=="__main__":
    run()

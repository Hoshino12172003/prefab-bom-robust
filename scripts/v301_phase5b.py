"""One scoped execution. No retries, inferred locks, or additional solver calls."""
import json
from pathlib import Path
import subprocess
import traceback

import gurobipy as gp
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.v301_phase4b import sha, stamp, save
from scripts.v301_phase5b_math import certificate, verify
from prefab_v301.adapter import ROOT, require
from prefab_v301.direct_check import matrix, check, witness
from prefab_v301.direct_input import rational
from prefab_v301.direct_stages import PARAMETERS
from prefab_v301.direct_preflight import semantic_hash
from prefab_v301.mechanism.inputs import restricted, CONFIG
from prefab_v301.mechanism.models import build
from prefab_v301.mechanism.costs import account
from prefab_v301.mechanism.plan import manifest
from prefab_v301.mechanism.benchmark import grid

BASE = "17540a35749c5e95219912850e8dec960311e482"
BRANCH = "codex/v301-phase5b-analytical-benchmark"
DOC = ROOT/"docs/v301_phase5b"
OUT = ROOT/"experiments/results/v301_phase5b"
PLAN = ROOT/"experiments/configs/v301_phase5b_manifest.json"
FORMAL = DOC/"execution.json"
AUTH = DOC/"authorization.json"
DOM = ("P1","P2","P3","OPEN")


def embedding(data,k,p):
    i = data.inst
    require(data.clock=="START" and not data.lifetime and not i.history and not i.plan
            and i.pre_days==(-4,-3,-2,-1) and i.post_days==tuple(range(8))
            and i.pre_totals=={"BUY":4} and i.post_totals=={"BUY":0}
            and i.pre_caps=={r:(4,)*4 for r in ("BUY","UT","PROC","TO")}
            and i.budget==8 and {lot.state:lot.quantity for lot in i.opening_lots if lot.quantity}
            =={("O","H_A"):6,("O","H_B"):6}
            and len(i.orders)==2 and all((o.release,o.due,o.quantity)==(0,2,4) for o in i.orders.values())
            and min(i.node_caps.values())>=16 and min(i.state_caps.values())>=16,"physical data")
    allowed = {("T","G")} if p=="P1" else {("T","M_A"),("T","M_B")}
    if p in ("P3","OPEN"):
        allowed.add(("T","G"))
    t = i.terminal
    require(t.allowed==allowed and t.min_shared==t.min_modules==int(p=="P3")
            and t.fixed_shared is None and t.fixed_total is None,"domain")
    require(set(i.scenarios)=={"A_OPEN","B_OPEN"},"scenarios")
    for w,s in i.scenarios.items():
        expected = {r:(4,)*8 for r in ("TO","UT")}
        expected.update(BUY=(2,)*8,PROC=(k,)+(4,)*7,ASSEMBLY=(8,)*8)
        for part in "AB":
            expected["ASM_"+part] = (6,)*8 if w[0]==part else (0,)*3+(6,)*5
        require(s.post_caps==expected,"capacity/recovery")
    return semantic_hash([list(i.activities.values()),list(i.orders.values()),i.opening_lots,
                          sorted(i.holding.items()),sorted(i.state_caps.items()),i.node_caps,
                          i.post_nominal_caps,i.pre_caps,t.shared,t.modules])


def freeze():
    candidate = json.loads(PLAN.read_bytes())
    require(candidate==manifest() and candidate["execution_authorized"] is False,"candidate drift")
    profile = json.loads((PLAN.parent/"v301_direct_validation_manifest_phase3.json").read_bytes())["profile"]
    params = {p:float(rational(profile[key])) for p,key in PARAMETERS}
    proof,original = verify(),grid()
    require(proof["checked"]==original["checked"]==34596 and proof["strict"]==original["strict"]==6804
            and not original["mismatches"],"analytical review")
    common = set()
    calls = []
    with gp.Env(params={"OutputFlag":0}) as env:
        for k in range(5):
            for p in DOM:
                data = restricted(k,p)
                common.add(embedding(data,k,p))
                d = build(data,env)
                try:
                    key = matrix(d)[3]
                    for level in (1,2,3):
                        row = candidate["main"][len(calls)]
                        require((row["k"],row["domain"],row["level"],row["identity"])==
                                (k,p,level,d.identity),"call mapping")
                        calls.append(dict(row,initial_matrix=key,input=data.identity(),
                                          rhs={w:s.rhs_sha256 for w,s in data.inst.scenarios.items()},
                                          objective=data.inst.objectives[level-1]))
                finally:
                    d.model.dispose()
    require(len(common)==1 and len(calls)==len(candidate["main"])==60,"panel")
    hashes = dict(candidate["sources"])
    for f in (Path(__file__),ROOT/"scripts/v301_phase5b_math.py",ROOT/"scripts/v301_phase4b.py",PLAN,
              DOC/"review.md",DOC/"preflight.txt",ROOT/"tests/test_v301_phase5b.py"):
        hashes[f.relative_to(ROOT).as_posix()] = sha(f)
    save(FORMAL,dict(baseline=BASE,branch=BRANCH,version=gp.gurobi.version(),params=params,
                     config=json.loads(CONFIG.read_bytes()),configuration_delta=[],common=common.pop(),
                     sources=hashes,proof=proof,grid=original,calls=calls,limit=60))


def gate():
    git = lambda *a:subprocess.check_output(["git",*a],text=True).strip()
    require(git("rev-parse","HEAD")==BASE and git("branch","--show-current")==BRANCH
            and not git("status","--porcelain","-uno"),"checkout")
    seal = json.loads((DOC/"seal.json").read_bytes())
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(seal["public"])).verify(
        bytes.fromhex(seal["signature"]),AUTH.read_bytes())
    a,m = json.loads(AUTH.read_bytes()),json.loads(FORMAL.read_bytes())
    require(a["manifest"]==sha(FORMAL) and a["execution_authorized"] is True and a["limit"]==60
            and m["version"]==list(gp.gurobi.version()) and len(m["calls"])==60
            and all(sha(ROOT/p)==h for p,h in m["sources"].items()),"seal drift")
    return m


def reserve(folder,n,row):
    require(1<=n<=60 and not (folder/"closed.json").exists() and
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
    expected = certificate(k,p)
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
            for index in range(0,60,3):
                first = m["calls"][index]
                k,p = first["k"],first["domain"]
                d = build(restricted(k,p),env)
                model = d.model
                try:
                    for param,value in m["params"].items():
                        model.setParam(param,value)
                    for j in range(3):
                        n = index+j+1
                        c = m["calls"][n-1]
                        snap = matrix(d)
                        require(sha(AUTH)==auth and sha(FORMAL)==seal and gate()==m and
                                c["id"]==f"K{k}-{p}-L{j+1}" and c["identity"]==d.identity
                                and c["input"]==d.data.identity() and len(d.locks)==j
                                and (j or snap[3]==c["initial_matrix"]) and model.NumStart==0
                                and all(getattr(model.Params,a)==v for a,v in m["params"].items()),"identity drift")
                        log,sol = OUT/f"{n}.log",OUT/f"{n}.sol"
                        model.Params.LogToConsole=0
                        model.Params.LogFile=str(log)
                        model.Params.OutputFlag=1
                        reserve(OUT,n,dict(call=c["id"],manifest=seal,authorization=auth,previous=previous,
                                           locks=d.locks,matrix=snap[3],start=stamp(),remaining=60-n))
                        try:
                            model.optimize()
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

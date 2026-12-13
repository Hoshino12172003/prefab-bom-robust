"""One-shot G1 execution. No CLI overrides, retries, alternate instances or solver options."""
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import traceback

import gurobipy as gp
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from prefab_v301.adapter import ROOT, require
from prefab_v301.direct_input import frozen, fixture, rational
from prefab_v301.direct_milp import Direct
from prefab_v301.direct_stages import Stages, configure, PARAMETERS

BASE = "6184599baba44318ea614e21c24cfc66bd101640"
BRANCH = "codex/v301-phase4a-g1-exact-validation"
MANIFEST = ROOT/"experiments/configs/v301_direct_validation_manifest_phase3.json"
M_HASH = "6318fbceeea87aa1955f07346b2d8f12a471bdf55de0b6aba4644022e4b399eb"
DOC = ROOT/"docs/v301_phase4a"
OUT = ROOT/"experiments/results/v301_phase4a"
CERT = ROOT/"docs/v301_phase2/V301_PHASE2_RECOMPUTED_LEVELS.json"
VERIFY = ROOT/"docs/v301_independent_pre_solve_audit/verify_witnesses.py"
IDS = ("B_T3_N2_K0", "B_T3_N2_K1")


def stamp():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, record):
    with path.open("x", encoding="utf8") as handle:
        json.dump(record, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.flush()
        os.fsync(handle.fileno())


def inputs():
    require(__debug__ and Path.cwd().resolve() == ROOT.resolve() and sha(MANIFEST) == M_HASH, "baseline")
    m, p = json.loads(MANIFEST.read_bytes()), frozen()
    require(m["profile"] == p["run_profile"] and sha(CERT) == p["source_identities"]["phase2_certificate_sha256"],
            "profile or certificate drift")
    for name, h in m["source_hashes"].items():
        require(sha(ROOT/"src/prefab_v301"/name) == h, "backend drift")
    for name, h in json.loads(CERT.read_bytes())["independent_evidence_sha256"].items():
        require(sha(ROOT/name) == h, "independent evidence drift")
    calls = m["calls"][:6]
    require([(c["fixture_id"], c["stage"], c["gate"]) for c in calls] ==
            [(i,j,"G1_CLOCK_INVARIANT") for i in IDS for j in (1,2,3)], "G1 scope")
    return m, calls


def authorization():
    git = lambda *a: subprocess.check_output(["git", *a], text=True).strip()
    require(git("branch","--show-current") == BRANCH and git("rev-parse","HEAD") == BASE
            and not git("status","--porcelain","-uno"), "unexpected tracked changes or branch")
    m, calls = inputs()
    payload = (DOC/"authorization.json").read_bytes()
    signature = json.loads((DOC/"seal.json").read_bytes())
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(signature["public"])).verify(
        bytes.fromhex(signature["signature"]), payload)
    auth = json.loads(payload)
    require(auth["baseline"] == BASE and auth["manifest"] == M_HASH and auth["version"] == list(gp.gurobi.version())
            and auth["profile"] == m["profile"] and auth["review"] == "PASS" and auth["limit"] == 6
            and auth["execution_authorized"] is True and auth["g1"] is True and auth["g2"] is False and auth["runner"] == sha(Path(__file__))
            and auth["calls"] == [c["call_sha256"] for c in calls], "authorization mismatch")
    for name, h in auth["evidence"].items():
        require(sha(ROOT/name) == h, "review drift")
    return sha256(payload).hexdigest(), m, calls


def reserve(folder, calls, number, row):
    require(1 <= number <= 6 and len(calls) == 6 and calls[number-1]["call_sha256"] == row["call"]
            and calls[number-1]["fixture_id"] == IDS[(number-1)//3]
            and calls[number-1]["stage"] == (number-1)%3+1, "scope or quota")
    require(not (folder/"closed.json").exists() and len(list(folder.glob("*.reserved.json"))) == number-1,
            "quota already consumed")
    if number > 1:
        past = folder/f"{number-1}.certified.json"
        require(past.exists() and sha(past) == row["previous"] and
                json.loads(past.read_bytes())["call"] == calls[number-2]["call_sha256"], "prior certificate")
    save(folder/f"{number}.reserved.json", row)


def independent(f, record):
    event = runpy.run_path(str(VERIFY))["event_line"]
    starts = lambda w: [(t,a,n) for s,t,a,n in record["activities"] if s == w]
    stock, cost, _, history = event(f,"PRE",{},starts("PRE"),{})
    original = stock.copy()
    for node,sku,q in f["normal_opening"]:
        stock[node,sku] += q
    dates, usage, scenes = {}, {}, {}
    movements = {"PRE": history}
    for w in f["post_caps"]:
        dates[w] = {o:t for s,t,o,n in record["deliveries"] if s == w and n == 1}
        _,_,(on,bd,_),movements[w] = event(f,"POST",stock,starts(w),dates[w],w)
        trace = record["scenarios"][w]
        require((on,bd,2-len(dates[w])) == (trace["otd"],trace["bd"],trace["unfilled"]), "service drift")
        scenes[w] = (on,bd)
    inventory = {(w,t,tuple(s)):q for (w,t,s),q in record["inventory"]}
    acts = {a["id"]:a for a in f["activity_rows"]}
    for w, days in movements.items():
        for day in days:
            t = 0 if day["day"]=="0-" else day["day"]
            onhand = {(n,s):q for n,s,q in day["in_hand"]}
            require(all(inventory[w,t,tuple(s)] == onhand.get(tuple(s),0) for s in f["legal_states"]), "stock")
        caps = f["pre_start_capacity"] if w=="PRE" else f["post_caps"][w]
        origin = -4 if w=="PRE" else 0
        usage[w] = {}
        for r, limits in caps.items():
            used = [sum(acts[a]["usage"].get(r,0)*q for t,a,q in starts(w) if t==j+origin)
                    for j in range(len(limits))]
            usage[w][r] = dict(used=used, spare=[n-u for n,u in zip(limits,used)])
    levels = (min(v[0] for v in scenes.values()), max(v[1] for v in scenes.values()), cost)
    require(levels == tuple(map(rational,record["levels"])), "independent replay drift")
    for key,j in (("worst_otd",0),("worst_bd",1)):
        require(set(record[key]) == {w for w,s in scenes.items() if s[j] == levels[j]}, "extreme set drift")
    fees, units = Counter(), Counter()
    for t,a,q in starts("PRE"):
        kind = a.split("_")[0]
        fees[kind] += q*rational(acts[a]["prep_incremental_cost"])
        units[kind] += q
    fees["HOLD"] = sum(q for day in history[:-1] for _,_,q in day["in_hand"])*rational(f["holding_cost"])
    require(sum(fees.values()) == cost, "fee drift")
    return dict(levels=list(map(str,levels)), inventory_T=[original["T",s] for s in ("G","M_A","M_B")],
                movements=movements, dates=dates, usage=usage, units=units, costs={k:str(v) for k,v in fees.items()})


def execute(auth_sha, m, calls):
    previous = None
    with gp.Env(params={"OutputFlag":0}) as env:
        for k, fid in enumerate(IDS):
            row = frozen()["fixtures"][k]
            d = Direct(fixture(row), env)
            model = d.model
            try:
                configure(model,m["profile"])
                seq = Stages(d,calls[3*k:3*k+3])
                for j in range(3):
                    n = 3*k+j+1
                    call = calls[n-1]
                    require(authorization()[0] == auth_sha, "authorization drift")
                    snap = seq.inspect_stage()
                    params = {p:getattr(model.Params,p) for p,_ in PARAMETERS}
                    require(all(params[p] == float(rational(m["profile"][key])) for p,key in PARAMETERS),
                            "profile drift")
                    logfile = OUT/f"{n}.log"
                    sol = OUT/f"{n}.sol"
                    require(not logfile.exists() and not sol.exists(), "no overwrite")
                    require(model.NumStart == 0, "unexpected explicit start")
                    model.Params.LogToConsole = 0
                    model.Params.LogFile = str(logfile)
                    model.Params.OutputFlag = 1
                    reserve(OUT,calls,n,dict(number=n, instance=fid, stage=j+1, call=call["call_sha256"],
                        authorization=auth_sha, manifest=M_HASH, input_file=m["phase2_sha256"],
                        input=row["math_sha256"], model=d.identity, matrix=snap[3], backend=m["source_hashes"],
                        version=gp.gurobi.version(), parameters=params, previous=previous, locks=d.locks,
                        start=stamp(), reserved=n, remaining=6-n))
                    try:
                        model.optimize()
                    except BaseException:
                        save(OUT/f"{n}.returned.json",dict(end=stamp(),error=traceback.format_exc(),state="exception"))
                        raise
                    finally:
                        model.Params.OutputFlag = 0
                        model.Params.LogFile = ""
                    stats = {p:getattr(model,p) for p in ("Status","Runtime","Work","NodeCount","SolCount")}
                    stats.update(end=stamp(),state="returned",call=call["call_sha256"])
                    if model.SolCount:
                        stats.update({p:getattr(model,p) for p in (
                            "ObjVal","ObjBound","ObjBoundC","MIPGap","ConstrVio","IntVio","BoundVio")})
                        stats["absolute_gap"] = abs(model.ObjVal-model.ObjBoundC)
                        model.write(str(sol))
                    save(OUT/f"{n}.returned.json", stats)
                    require(logfile.stat().st_size and sol.stat().st_size and stats["absolute_gap"] <= 1e-8,
                            "raw evidence or bound")
                    record = seq.accept()
                    audit = independent(row["full_input"],record)
                    expected = json.loads(CERT.read_bytes())["references"][fid]["adopted"]
                    require(all(Fraction(audit["levels"][s]) == rational(expected[f"z{s+1}"]) for s in range(j+1)),
                            "certificate mismatch")
                    proof = OUT/f"{n}.certified.json"
                    save(proof,dict(call=call["call_sha256"], raw_log=sha(logfile), solution=sha(sol),
                                    returned=sha(OUT/f"{n}.returned.json"),reserved=sha(OUT/f"{n}.reserved.json"),
                                    record=record, independent=audit, result="PASS"))
                    previous = sha(proof)
                    print(n, fid, j+1, audit["levels"], stats["Runtime"],flush=True)
            finally:
                model.dispose()


if __name__ == "__main__":
    args = authorization()
    OUT.mkdir(parents=True,exist_ok=False)  # persistent single-use latch even after process death
    save(OUT/"activated.json",dict(seal=sha(DOC/"seal.json"),authorization=args[0],started=stamp()))
    status = "STOPPED"
    try:
        execute(*args)
        status = "COMPLETE"
    except BaseException:
        save(OUT/"failure.json",dict(error=traceback.format_exc()))
        raise
    finally:
        used = len(list(OUT.glob("*.reserved.json")))
        save(OUT/"closed.json",dict(state=status,execution_authorized=False,used=used,remaining=6-used,
                                    certified=len(list(OUT.glob("*.certified.json"))),closed=stamp()))

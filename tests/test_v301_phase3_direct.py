"""Build/export only. Never send work to a solver."""
from pathlib import Path
from tempfile import TemporaryDirectory

import csv
import json
from dataclasses import replace

import gurobipy as gp
import pytest

from prefab_v301.adapter import InputError, Lot, PlanRow, compile_instance, load_candidate
from prefab_v301.direct_audit import CANDIDATE, EVIDENCE, audit, reference
from prefab_v301.direct_check import check, matrix, residuals
from prefab_v301.direct_input import Input, fixture, frozen
from prefab_v301.direct_milp import Direct
from prefab_v301.direct_stages import Stages, configure


@pytest.fixture(scope="module")
def env():
    with gp.Env(params={"OutputFlag": 0}) as e:
        yield e


@pytest.fixture(scope="module")
def manifest(env):
    with TemporaryDirectory() as tmp:
        result = audit(env, Path(tmp))
        assert len(list(Path(tmp).glob("*.lp"))) == 18
    assert result == json.loads(CANDIDATE.read_bytes())
    return result


def test_complete_replay(manifest):
    assert list(manifest["unlocked_replays"].values()) == [108,108,14,2,15,1]
    assert not manifest["execution_authorized"] and all(not g["execution_authorized"] for g in manifest["gates"].values())
    assert all(not c["execution_authorized"] for c in manifest["calls"])


def model(env, j):
    return Direct(fixture(frozen()["fixtures"][j]), env)


def simulated(d, row):
    v, levels = reference(d, row)
    value = check(d, matrix(d), v, levels)
    return dict(values=v, status=gp.GRB.OPTIMAL, incumbent=value, bound=value, gap=0)


@pytest.mark.parametrize("j", range(6))
def test_three_stages(env, manifest, j):
    d = model(env,j)
    seq = Stages(d, manifest["calls"][3*j:3*j+3], simulated=True)
    for level in (1,2,3):
        assert len(d.locks) == level-1
        assert d.model.Status == gp.GRB.LOADED
        if level == 2:
            assert d.b.Obj == 1 and d.z.Obj == 0
        if level == 3:
            assert d.b.Obj == d.z.Obj == 0
        r = seq.accept(simulated(d, frozen()["fixtures"][j]))
        assert r["stage"] == level and r["simulated"]
        assert r["scenario_label"] == "FEASIBLE_TRACE_NOT_EXACT_Q"
    with TemporaryDirectory() as tmp:
        seq.save(tmp)
        assert (Path(tmp)/"simulation"/(seq.chain_id+".json")).exists()
    with pytest.raises(InputError, match="closed"):
        seq.accept({})


@pytest.mark.parametrize("error", ["timeout","gap","bound","fraction","objective","tamper","real"])
def test_stop(env, manifest, error):
    d = model(env,0)
    configure(d.model, frozen()["run_profile"])
    seq = Stages(d, manifest["calls"][:3], simulated=error!="real")
    obs = simulated(d, frozen()["fixtures"][0])
    if error == "timeout":
        obs["status"] = gp.GRB.TIME_LIMIT
    elif error == "gap":
        obs["gap"] = .1
    elif error == "bound":
        obs["bound"] += 1
    elif error == "fraction":
        obs["values"][0] += .01
    elif error == "objective":
        obs["incumbent"] = 0
    elif error == "tamper":
        d.z.UB = 0
    with pytest.raises(InputError):
        seq.accept(obs)
    assert seq.failure and seq.stopped and not d.locks


def test_predecessor(env, manifest):
    d = model(env,0)
    seq = Stages(d, manifest["calls"][:3], simulated=True)
    seq.accept(simulated(d, frozen()["fixtures"][0]))["stage"] = 9
    with pytest.raises(InputError, match="prior certificate"):
        seq.accept({})


def coeff(d, row, col):
    return d.model.getCoeff(d.rows[row], d.v[col])


def test_shared_pre_and_joint_consumption(env):
    d = model(env,1)
    for w in ("A_OPEN","B_OPEN"):
        g = ("T","G")
        row = ("flow",w,0,g)
        assert coeff(d,row,("I","PRE",0,g)) == -1
        for p in "AB":
            assert coeff(d,row,("x",w,0,"MAKE_"+p)) == 1
            assert coeff(d,("day",w,0,"PROC"),("x",w,0,"MAKE_"+p)) == 1
        assert coeff(d,("flow",w,1,("T","M_A")),("x",w,0,"MAKE_A")) == -1
        assert coeff(d,("flow",w,0,("O","P_A")),("y",w,0,"A")) == 1
        assert coeff(d,("ceiling",w),("U",w,2,"A")) == -1
        assert coeff(d,("ceiling",w),("U",w,1,"A")) == 0
        assert coeff(d,("floor",w),("y",w,2,"A")) == -1
        assert coeff(d,("floor",w),("y",w,3,"A")) == 0


@pytest.mark.parametrize("key", [
    ("x","A_OPEN",0,"MAKE_A"), ("y","A_OPEN",0,"B"), ("I","PRE",0,("U","G")),
    ("U","B_OPEN",2,"B"), ("b",), ("z",)])
def test_corrupted_solution(env,key):
    d = model(env,1)
    v, _ = reference(d, frozen()["fixtures"][1])
    v[d.v[key].index] += -1 if key == ("b",) else 1
    assert residuals(matrix(d), v)


def test_all_dates_including_rejected(env):
    models = {d.data.inst.experiment_id:d for d in (model(env,j) for j in range(2,6))}
    with (EVIDENCE/"PHASE2_G2_CLOCK_ENUMERATION.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 42
    for r in rows:
        if not r["start"]:
            continue
        d = models[r["fixture_id"]]
        w = "PRE" if r["phase"] == "PRE" else r["scenario"]
        t = int(r["start"])
        col = ("x",w,t,"BUY_G")
        if r["feasibility"] == "FINISH_BEYOND_H":
            assert col not in d.v
            continue
        k = int(r["charge_slot"].rstrip("-"))
        assert coeff(d,("day",w,k,"BUY"),col) == 1
        assert d.v[col].UB == int(r["daily_buy_cap"])
        if w == "PRE":
            assert coeff(d,("budget",),col) == d.scale
            if r["feasibility"] == "OVER_PRE_BUDGET":
                assert coeff(d,("budget",),("I",w,-1,("U","G"))) == 1
                assert d.rows["budget",].RHS == 16


def test_zero_lead_and_contract(env):
    data = fixture(frozen()["fixtures"][5])
    i = data.inst
    acts = dict(i.activities)
    acts["BUY_G"] = replace(acts["BUY_G"],lead=0)
    d = Direct(replace(data,inst=replace(i,activities=acts),lifetime={"BUY":1}),env)
    w = next(iter(i.scenarios))
    for phase, day in (("PRE",-1),(w,0)):
        col = ("x",phase,day,"BUY_G")
        assert coeff(d,("day",phase,day,"BUY"),col) == 1
        assert coeff(d,("contract",w,"BUY"),col) == 1
    assert ("x","PRE",0,"BUY_G") not in d.v
    assert ("x",w,4,"SHIP_G") not in d.v


def test_historical_arrival_and_release(env):
    data = fixture(frozen()["fixtures"][2])
    i = data.inst
    state = ("T","M_A")
    hist = Lot("l",state,1,1,"history")
    i = replace(i,history=(hist,),orders={"A":replace(i.orders["A"],release=2)})
    d = Direct(replace(data,inst=i),env)
    assert ("x","NR",1,"ASSEMBLE_A") not in d.v and ("y","NR",1,"A") not in d.v
    assert d.rows["flow","NR",1,state].RHS == 1
    assert d.rows["flow","NR",0,state].RHS == 0
    with pytest.raises(InputError):
        Direct(replace(data,inst=replace(i,history=(hist,hist))),env)


@pytest.mark.parametrize("mode,sense", [("UPPER","<"),("FIXED","=")])
def test_normal_plan_mode(env,mode,sense):
    data = fixture(frozen()["fixtures"][2])
    i = replace(data.inst,plan_mode=mode,plan=(PlanRow("a",0,1,("MAKE_A",)),))
    d = Direct(replace(data,inst=i),env)
    assert d.rows["plan","NR",0].Sense == sense
    assert coeff(d,("plan","NR",0),("x","NR",0,"MAKE_A")) == 1


def test_calendar_required(env):
    with pytest.raises(InputError,match="calendar"):
        Direct(replace(fixture(frozen()["fixtures"][5]),receipt_pre={}),env)


@pytest.mark.parametrize("case,policy", [("A","unrestricted"),("B","OPEN")])
def test_case_input_only(case,policy):
    i = compile_instance(load_candidate(case),"BASE",policy)
    resources = frozenset(r for a in i.activities.values() if a.kind=="purchase" for r,_ in a.uses)
    assert Input(i,"START",resources,{},{}).identity()


def test_bd_slack_is_not_a_second_level_certificate(env, manifest):
    d = model(env,0)
    seq = Stages(d,manifest["calls"][:3],simulated=True)
    row = frozen()["fixtures"][0]
    obs = simulated(d,row)
    obs["values"][d.b.index] += 1  # valid slack on L1 only
    seq.accept(obs)
    obs = simulated(d,row)
    obs["values"][d.b.index] += 1
    with pytest.raises(InputError, match="objective mismatch"):
        seq.accept(obs)


def test_zero_minus_budget_and_arrival(env):
    d = model(env,5)
    x = ("x","PRE",-2,"BUY_G")
    assert coeff(d,("flow","PRE",-1,("U","G")),x) == -1
    v = [0]*len(d.v)
    v[d.v[x].index] = v[d.v["I","PRE",-1,("U","G")].index] = 1
    assert ("budget",) in residuals(matrix(d),v)
    assert d.v["x","PRE",-1,"BUY_G"].UB == 0
    assert ("x","PRE",0,"BUY_G") not in d.v


def test_combined_storage(env):
    data = fixture(frozen()["fixtures"][0])
    i = data.inst
    ordinary = Lot("extra",("T","G"),1,0,"opening")
    d = Direct(replace(data, inst=replace(i,opening_lots=i.opening_lots+(ordinary,),
                                           node_caps={**i.node_caps,"T":2})),env)
    row = ("slots","A_OPEN",0,"T")
    assert d.rows[row].RHS == 1
    assert all(coeff(d,row,("I","PRE",0,("T",s))) == 1 for s in ("G","M_A","M_B"))


def test_shared_procurement_across_phases(env):
    data = fixture(frozen()["fixtures"][3])
    d = Direct(replace(data,lifetime={"BUY":0}),env)
    with pytest.raises(InputError, match="lifetime"):
        reference(d, frozen()["fixtures"][3])
    v, _ = reference(model(env,3), frozen()["fixtures"][3])
    assert residuals(matrix(d),v) == [("contract","NO_POST_ACQUISITION","BUY")]


def test_cross_boundary_and_bad_clock(env):
    data = fixture(frozen()["fixtures"][0])
    i = data.inst
    a = replace(i.activities["BUY_G"],lead=2)
    d = Direct(replace(data,inst=replace(i,activities={**i.activities,a.id:a})),env)
    assert ("x","PRE",-1,a.id) not in d.v
    assert coeff(d,("flow","PRE",0,("U","G")),("x","PRE",-2,a.id)) == -1
    with pytest.raises(InputError,match="clock"):
        Direct(replace(data,clock="UNKNOWN"),env)


def test_no_lock_without_solver_proof(env, manifest):
    d = model(env,0)
    configure(d.model, manifest["profile"])
    seq = Stages(d,manifest["calls"][:3])
    with pytest.raises(InputError,match="no certified solver result"):
        seq.accept()
    assert seq.failure["status"] == gp.GRB.LOADED and not d.locks


def test_wrong_target_cannot_pass_joint_locks(env, manifest):
    d = model(env,1)
    seq = Stages(d,manifest["calls"][3:6],simulated=True)
    row = frozen()["fixtures"][1]
    seq.accept(simulated(d,row))
    seq.accept(simulated(d,row))
    v, _ = reference(d,row)
    for k, goal in (("z","lockOTD"),("b","lockBD")):
        bad = v.copy()
        bad[d.v[k,].index] -= 1
        assert (goal,) in residuals(matrix(d),bad)
    assert coeff(d,("budget",),("x","PRE",-1,"MAKE_A")) == d.v["x","PRE",-1,"MAKE_A"].Obj == 8

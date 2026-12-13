"""G1 preflight: derive required coefficient families from the raw fixture."""
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
import gurobipy as gp
from prefab_v301.adapter import InputError
from prefab_v301.direct_audit import reference
from prefab_v301.direct_check import matrix
from scripts.v301_phase4a import (inputs, frozen, independent, fixture, Direct, Stages,
                                 configure, reserve, save, sha)


@pytest.mark.parametrize("k",[0,1])
def test_g1_from_physical_incidence(k):
    manifest,calls = inputs()
    row = frozen()["fixtures"][k]
    f = row["full_input"]
    with gp.Env(params={"OutputFlag":0}) as env:
        d = Direct(fixture(row),env)
        configure(d.model,manifest["profile"])
        seq = Stages(d,calls[3*k:3*k+3],simulated=True)
        cols,rows,_,_ = matrix(d)
        table = {key:(sign,rhs,{cols[j][0]:n for j,n in terms}) for key,sign,rhs,terms in rows}
        states = list(map(tuple,f["legal_states"]))
        fees = {}
        for w in ["PRE",*f["post_caps"]]:
            pre = w=="PRE"
            acts = [a for a in f["activity_rows"] if not pre or a["id"] in f["pre_activity_ids"]]
            days = range(-4,1) if pre else range(5)
            starts = {(t,a["id"]) for t in days for a in acts if t+a["lead"]<=days[-1]}
            assert starts == {(t,a) for typ,s,t,a in (v for v in d.v if len(v)==4) if typ=="x" and s==w}
            assert table["total",w,"BUY"] == ("<",2 if pre else 0,
                {("x",w,t,a):1 for t,a in starts if a=="BUY_G"})
            for t in days:
                for state in states:
                    exp = {("I",w,t,state):1}
                    if t>days[0]:
                        exp["I",w,t-1,state] = -1
                    elif not pre:
                        exp["I","PRE",0,state] = -1
                    for a in acts:
                        for field,delta,sign in [("inputs",0,1),("outputs",a["lead"],-1)]:
                            for n,s,q in a[field]:
                                if (n,s)==state and (t-delta,a["id"]) in starts:
                                    exp["x",w,t-delta,a["id"]] = sign*q
                    if not pre and state[1].startswith("P_"):
                        exp["y",w,t,state[1][-1]] = 1
                    opening = int(not pre and t==0 and state[1] in ("H_A","H_B"))
                    assert table["flow",w,t,state] == ("=",opening,exp)
                    if pre and t<0:
                        fees["I",w,t,state] = 1
                    if pre and t==0:
                        assert d.v["I",w,t,state].UB == (24 if state[0]=="T" else 0)
                caps = f["pre_start_capacity"] if pre else f["post_caps"][w]
                for r,slots in caps.items():
                    use = {("x",w,t,a["id"]):a["usage"][r] for a in acts
                           if r in a["usage"] and (t,a["id"]) in starts}
                    if use:
                        assert table["day",w,t,r] == ("<",slots[t-days[0]],use)
                if not pre:
                    for o in "AB":
                        exp = {("U",w,t,o):1,("y",w,t,o):1}
                        if t:
                            exp["U",w,t-1,o] = -1
                        assert table["order",w,t,o] == ("=",int(t==0),exp)
            if pre:
                for t,a in starts:
                    fees["x",w,t,a] = {"BUY":16,"SHIP":4,"MAKE":8}[a.split("_")[0]]
            else:
                assert table["floor",w] == ("<",0,{("z",):1,**{("y",w,t,o):-1 for t in range(3) for o in "AB"}})
                assert table["ceiling",w] == (">",0,{("b",):1,**{("U",w,t,o):-1 for t in range(2,5) for o in "AB"}})
        assert table["budget",] == ("<",128,fees)
        assert d.model.NumStart==0
        values,levels = reference(d,row)
        for j in range(3):
            ticks = int(levels[j]*(16 if j==2 else 1))
            if j==2:
                assert {key:int(v.Obj) for key,v in d.v.items() if v.Obj}==fees
            record = seq.accept(dict(status=2,values=values,incumbent=ticks,bound=ticks,gap=0))
            assert independent(f,record)["levels"] == list(map(str,levels))
        d.model.dispose()


def test_one_shot_quota():
    _, calls = inputs()
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        row=dict(call=calls[0]["call_sha256"])
        reserve(folder,calls,1,row)
        for n in (1,2,7):
            with pytest.raises(InputError):
                reserve(folder,calls,n,row)
        second=dict(call=calls[1]["call_sha256"],previous=None)
        with pytest.raises(InputError):
            reserve(folder,calls,2,second)
        past=folder/"1.certified.json"
        save(past,row)
        second["previous"]=sha(past)
        reserve(folder,calls,2,second)
        save(folder/"closed.json",{})
        with pytest.raises(InputError):
            reserve(folder,calls,3,dict(call=calls[2]["call_sha256"]))


def test_reject_wrong_stage_and_gate():
    m,calls=inputs()
    with TemporaryDirectory() as tmp:
        for c in (calls[1],m["calls"][6]):
            with pytest.raises(InputError):
                reserve(Path(tmp),calls,1,dict(call=c["call_sha256"]))

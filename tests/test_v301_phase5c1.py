"""Exact projection and matrix substitution only. No solver dispatch."""
from collections import Counter
from fractions import Fraction
import json

import gurobipy as gp
import pytest

from scripts.v301_phase5c1 import (CUTS, DOC, PLAN, POLICIES, choices, configuration,
                                   data_at, minimum, values, vectors)
from scripts.v301_phase5c1_math import audit
from prefab_v301.direct_check import witness, vector, matrix, residuals
from prefab_v301.mechanism.models import build


def test_enumeration():
    assert json.loads(json.dumps(audit()))==json.loads((DOC/"enumeration.json").read_bytes())
    assert minimum(1,1,1,1,40,16)==(40,1,1)
    assert values(1,1,1,40,40,16)==(1,0,None,1)
    assert minimum(2,1,1,1,32,16)==(32,0,1)
    assert minimum(1,1,0,1,20,28) is None


def test_plan():
    panel = configuration()
    assert panel==json.loads(PLAN.read_bytes()) and not panel["execution_authorized"]
    assert len(panel["calls"])==len({c["id"] for c in panel["calls"]})==186
    assert Counter(c["action"] for c in panel["combinations"])==dict(
        DIRECT=62,EXACT_HISTORY=20,NESTED_CERTIFICATE=198,ONLY_ZERO=20,PROVED_INFEASIBLE=20)
    seen = {}
    for c in panel["combinations"]:
        k,p,t = c["k"],c["policy"],c["budget_ticks"]
        score,_ = choices(k,p,t)
        if "parent" in c:
            assert seen[c["parent"]]==(k,p,score)
        seen[c["id"]] = (k,p,score)


def test_intervals():
    assert CUTS==[0,20,28,40,48,56,60,68,76,80,84,88,96,104,112]
    for k in range(5):
        for t in range(129):
            x,y,z,o = values(4,4,k,t,20,28)
            assert (o>max(x,y))==((k==1 and 76<=t<112) or (k==2 and t>=96))
            assert (z is None)==(t<48)
    assert choices(1,"OPEN",76)==((-2,31,76),[(1,1,1)])


def schedule(data,k,g,a,b):
    prep = {(-3,"BUY_G"):a+b,(-2,"SHIP_G"):a+b,(-1,"MAKE_A"):a,(-1,"MAKE_B"):b,
            (-2,"BUY_G"):g,(-1,"SHIP_G"):g}
    recourse = {}
    for p,other,ready,late in [("A","B",a,b),("B","A",b,a)]:
        q = min(g,k)
        actions = {(0,"MAKE_"+p):q,(1,"MAKE_"+p):g-q,(1,"SHIP_"+p):ready+q,
                   (2,"SHIP_"+p):g-q,(2,"SHIP_"+other):late,(2,"ASSEMBLE_"+p):ready+q,
                   (3,"ASSEMBLE_"+p):g-q,(3,"ASSEMBLE_"+other):late}
        deliveries = {(2,"ORDER_"+p):ready+q,(3,"ORDER_"+p):g-q,(3,"ORDER_"+other):late}
        recourse[p+"_OPEN"] = actions,deliveries
    return witness(data,prep,recourse)


@pytest.mark.parametrize("k",range(5))
def test_budget_matrices(k):
    base = data_at(k,"OPEN",128)
    plans = {s:schedule(base,k,*s) for s in vectors(4)}
    assert len(plans)==35
    with gp.Env(params={"OutputFlag":0}) as env:
        for p in POLICIES:
            for t in CUTS:
                d = build(data_at(k,p,t),env)
                snap = matrix(d)
                assert d.scale==16 and d.rows["budget",].RHS==t
                feasible = []
                for (g,a,b),(x,(v,bd,fee),_) in plans.items():
                    n = g+a+b
                    assert fee==Fraction(20*g+28*(a+b),16)
                    assert v==min(g,k)+min(a,b) and bd==48-5*n-v
                    valid = {"OPEN":True,"P1":a+b==0,"P2":g==0,"P3":g*(a+b)>0}[p]
                    errors = residuals(snap,vector(d,x))
                    assert (("budget",) in errors)==(16*fee>t)
                    assert (not errors)==(valid and 16*fee<=t)
                    if not errors:
                        feasible.append((-v,bd,16*fee))
                assert min(feasible,default=None)==choices(k,p,t)[0]
                d.model.dispose()


def test_early_purchase_can_cost_more():
    data = data_at(1,"OPEN",128)
    pre = {(-4,"BUY_G"):1,(-1,"SHIP_G"):1}
    _,levels,_ = witness(data,pre,{w:({},{}) for w in data.inst.scenarios})
    assert levels[2]==Fraction(22,16)

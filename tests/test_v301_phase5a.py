"""Phase 5A: all plans constructed by hand, no optimization."""
import ast
from dataclasses import replace
from fractions import Fraction
import json

import gurobipy as gp
import pytest

from prefab_v301.adapter import ROOT, InputError, compile_instance, load_candidate
from prefab_v301.direct_input import Input
from prefab_v301.direct_check import matrix, residuals, vector, witness
from prefab_v301.direct_preflight import semantic_hash
from prefab_v301.mechanism.benchmark import grid, values
from prefab_v301.mechanism.inputs import DOMAINS, restricted, domain
from prefab_v301.mechanism.costs import account
from prefab_v301.mechanism.models import (build, classify, Evidence, extremum, reconcile,
                                          scenario, shared_keys)
from prefab_v301.mechanism.plan import manifest


@pytest.fixture(scope="module")
def env():
    with gp.Env(params={"OutputFlag":0}) as e:
        yield e


def plan(data,g,a,b,k):
    prep = {(-3,"BUY_G"):a+b,(-2,"SHIP_G"):a+b,(-1,"MAKE_A"):a,(-1,"MAKE_B"):b,
            (-2,"BUY_G"):g,(-1,"SHIP_G"):g}
    responses = {}
    for p,n in zip("AB",(a,b)):
        q = min(g,k)
        starts = {(0,"MAKE_"+p):q,(1,"SHIP_"+p):q+n,(2,"ASSEMBLE_"+p):q+n}
        responses[p+"_OPEN"] = starts,{(2,"ORDER_"+p):q+n}
    return witness(data,prep,responses)


@pytest.mark.parametrize("k",range(5))
def test_all_terminal_projections(k,env):
    base = restricted(k,"OPEN")
    models = {p:build(restricted(k,p),env) for p in DOMAINS}
    snapshots = {p:matrix(d) for p,d in models.items()}
    best = dict.fromkeys(DOMAINS,-1)
    for g in range(5):
        for a in range(5-g):
            for b in range(5-g-a):
                x,(z,_,cost),_ = plan(base,g,a,b,k)
                assert z==min(a,b)+min(g,k) and cost==Fraction(5*g+7*(a+b),4)<=8
                ok = dict(P1=a+b==0,P2=g==0,P3=g>0 and a+b>0,OPEN=True,ZERO=g+a+b==0)
                for p,d in models.items():
                    assert (not residuals(snapshots[p],vector(d,x)))==ok[p]
                    if ok[p]:
                        best[p] = max(best[p],z)
    assert best==dict(values(4,4,k),ZERO=0)
    for d in models.values():
        d.model.dispose()


def test_infeasible_mixed(env):
    data = restricted(0,"P3")
    d = build(replace(data,inst=replace(data.inst,pre_totals={"BUY":1})),env)
    assert d.rows["total","PRE","BUY"].RHS==1
    assert d.rows["minG",].RHS+d.rows["minM",].RHS==2
    assert values(1,1,0)["P3"] is None
    d.model.dispose()


def test_fixed_tags(env):
    data = restricted(2,"OPEN")
    x,_,_ = plan(data,2,0,0,2)
    d = build(data,env,"FIXED_USE")
    snap = matrix(d)
    t = ("T","G")
    x["tag",t,"A"] = 2
    for p in "AB":
        x["tracked",p+"_OPEN",0,"MAKE_"+p,p] = 2
    assert ("available","B_OPEN",0,t,"B") in residuals(snap,vector(d,x))
    x["tag",t,"B"] = 2
    assert ("assign",t) in residuals(snap,vector(d,x))
    x,_,_ = plan(data,2,0,0,1)
    for p in "AB":
        x["tag",t,p] = 1
        x["tracked",p+"_OPEN",0,"MAKE_"+p,p] = 1
    assert not residuals(snap,vector(d,x))
    del x["tracked","A_OPEN",0,"MAKE_A","A"]
    assert ("outside","A_OPEN",0,t) in residuals(snap,vector(d,x))
    physical = {key:x.get(key,0) for key in shared_keys(d,False)}
    joint = build(data,env,"FIXED_USE",physical)
    assert sum(key[0]=="fixed" for key in joint.rows)==len(physical)
    with pytest.raises(InputError):
        scenario(data,env,"FIXED_USE",physical,"A_OPEN","Q")
    joint.model.dispose()
    d.model.dispose()


def test_upstream_labels_and_external_pool(env):
    i = compile_instance(load_candidate("B"),"BASE","OPEN")
    data = domain(Input(i,"START",frozenset({"BUY"}),{},{}),"OPEN")
    d = build(data,env,"FIXED_USE")
    snap = matrix(d)
    def trace(buy):
        actions = {(0,"SHIP_G"):1,(1,"MAKE_A"):1}
        if buy:
            actions.update({(0,"BUY_G"):1,(1,"SHIP_G"):1,(2,"MAKE_B"):1})
        x,_,_ = witness(data,{(-1,"BUY_G"):1},{w:(actions if w=="NR" else {},{}) for w in i.scenarios})
        x["tag",("U","G"),"A"] = 1
        x["tracked","NR",0,"SHIP_G","A"] = 1
        x["tracked","NR",1,"MAKE_A","A"] = 1
        return x
    x = trace(True)
    assert not residuals(snap,vector(d,x))
    x["tracked","NR",0,"SHIP_G","B"] = 1
    assert ("shipped","NR",0) in residuals(snap,vector(d,x))
    x = trace(False)
    del x["tracked","NR",1,"MAKE_A","A"]
    assert ("outside","NR",1,("T","G")) in residuals(snap,vector(d,x))
    d.model.dispose()


def test_fixed_recourse(env):
    data = restricted(2,"OPEN")
    x,_,_ = plan(data,2,1,1,2)
    d = build(data,env)
    pol = {key:x.get(key,0) for key in shared_keys(d)}
    mode = "ADAPTIVE_USE"
    base = semantic_hash([data.identity(),mode,sorted(pol.items())])
    with pytest.raises(InputError):
        scenario(data,env,mode,{k:v for k,v in pol.items() if k[0]=="I"},"A_OPEN","Q")
    records = {}
    for w in data.inst.scenarios:
        q = scenario(data,env,mode,pol,w,"Q")
        assert all(("fixed",*key) in q.rows for key in pol)
        assert set(q.data.inst.scenarios)=={w}
        cert = Evidence(q.identity,"OPTIMAL",3,3)
        lex = scenario(data,env,mode,pol,w,"D_lex",cert)
        with pytest.raises(InputError):
            scenario(data,env,mode,pol,w,"D_robust",cert)
        r = scenario(data,env,mode,pol,w,"D_robust",Evidence(semantic_hash([base,"robust_L1"]),"OPTIMAL",3,3))
        assert lex.rows["service","D_lex"].Sense=="=" and r.rows["service","D_robust"].Sense==">"
        records[w] = cert,Evidence(lex.identity,"OPTIMAL",25,25),Evidence(r.identity,"OPTIMAL",25,25)
        for model in (q,lex,r):
            model.model.dispose()
    # Mock controller messages only.
    assert len(reconcile(data,mode,pol,(3,25),records))==2
    with pytest.raises(InputError):
        reconcile(data,mode,pol,(3,8),records)
    d.model.dispose()


@pytest.mark.parametrize("level,field,sense",[(1,"g",1),(2,"m",-1),(3,("T","M_A"),1)])
def test_face(env,level,field,sense):
    d = build(restricted(2,"OPEN"),env)
    prefix,proofs = [],[]
    for value in (3,25,96)[:level]:
        proofs.append(Evidence(semantic_hash([d.identity,"level",prefix]),"OPTIMAL",value,value))
        prefix.append(value)
    extremum(d,proofs,field,sense)
    assert d.model.ModelSense==sense and d.rows["face",level].RHS==prefix[-1]
    assert sum(v.Obj for v in d.v.values())=={"g":2,"m":4}.get(field,1)
    d.model.dispose()


def test_classification():
    rows = dict(P1=(2,4,4),P2=(2,3,5),P3=(2,3,4),OPEN=(2,3,4),ZERO=(0,9,0))
    assert [classify(rows,j) for j in (1,2,3)]==["MULTIPLE_OPTIMAL_FORMS"]*2+["MIXED_STRICT"]
    assert classify(dict.fromkeys(DOMAINS,"INFEASIBLE"),1)=="INFEASIBLE"
    assert classify(dict.fromkeys(DOMAINS,(0,)),1)=="ZERO_PROTECTION_OPTIMAL"
    assert classify({},1)=="UNRESOLVED"
    for p,expected in (("P1","PURE_GENERIC_STRICT"),("P2","PURE_DEDICATED_STRICT")):
        assert classify(dict(rows,OPEN=(3,),**{p:(3,)}),1)==expected


def test_account(env):
    data = restricted(2,"OPEN")
    d = build(data,env)
    x,_,_ = plan(data,2,1,1,2)
    full = dict(zip(d.v,vector(d,x)))
    result = account(d,full)
    assert result["PRE"]["total"]==6 and result["PRE"]["processing"]==1
    assert result["A_OPEN"]["total"] is None
    assert result["A_OPEN"]["purchase"] is None
    rates = dict.fromkeys(data.inst.activities,Fraction(1,2))
    cost = account(d,full,rates,dict.fromkeys(data.inst.states,1),"SYNTHETIC_TEST")
    assert cost["A_OPEN"]["processing"]==1 and cost["A_OPEN"]["holding"]>0
    assert cost["PRE"]==result["PRE"]
    d.model.dispose()


def test_proof_grid():
    assert grid()==dict(checked=34596,mismatches=0,first_failure=None,strict=6804)
    assert values(0,0,0)["P3"] is None
    assert values(4,2,2)["OPEN"]==2


def test_no_dispatch():
    frozen = json.loads((ROOT/"experiments/configs/v301_phase5b_manifest.json").read_text())
    assert manifest()==frozen and frozen["execution_authorized"] is False
    assert len({r["id"] for r in frozen["main"]})==60
    for source in (ROOT/"src/prefab_v301/mechanism").glob("*.py"):
        assert not any(isinstance(n,ast.Attribute) and n.attr.startswith("optimize")
                       for n in ast.walk(ast.parse(source.read_text())))

def test_nonbinding_scenario_is_not_exact_q(env):
    data = restricted(2,"OPEN")
    x,_,_ = plan(data,2,0,0,2)
    d = build(data,env)
    pol = {key:x.get(key,0) for key in shared_keys(d)}
    d.model.dispose()
    base = semantic_hash([data.identity(),"ADAPTIVE_USE",sorted(pol.items())])
    # Artificial evidence for control semantics only, unrelated to this instance's optimum.
    def mock(w,q,l,r):
        return tuple(Evidence(semantic_hash([base,w,m,f]),"OPTIMAL",v,v)
                     for m,f,v in (("Q",None,q),("D_lex",q,l),("D_robust",1,r)))
    records = {"A_OPEN":mock("A_OPEN",1,3,3),"B_OPEN":mock("B_OPEN",2,5,2)}
    scores = reconcile(data,"ADAPTIVE_USE",pol,(1,3),records)
    assert max(l for _,l,_ in scores.values())==5
    assert max(r for _,_,r in scores.values())==3
    with pytest.raises(InputError):
        reconcile(data,"ADAPTIVE_USE",pol,(1,5),records)
    with pytest.raises(InputError):
        scenario(data,env,"ADAPTIVE_USE",pol,"A_OPEN","D_lex",
                 replace(records["A_OPEN"][0],status="TIME_LIMIT"))


def test_zero_tie_is_not_unique():
    rows = dict.fromkeys(DOMAINS,(0,48,0))
    rows["P3"] = (0,48,3)
    assert classify(rows,1)=="ZERO_PROTECTION_OPTIMAL"
    assert rows["P3"][0]==rows["ZERO"][0]
    rows["P2"] = (None,)
    assert classify(rows,1)=="UNRESOLVED"


def test_specific_expected_vectors():
    assert [tuple(values(4,4,k).values()) for k in range(5)]==[
        (0,2,1,2),(1,2,2,2),(2,2,3,3),(3,2,3,3),(4,2,3,4)]

"""No optimization. All certificate examples below are mock interface data."""
import hashlib
from dataclasses import replace
from fractions import Fraction
import gurobipy as gp
import pytest

from prefab_v301.adapter import InputError
from prefab_v301.verification import replay
from prefab_v301_casea.evidence import prepare
from prefab_v301_casea.model import (panel, policy_key, policy_scores, gains, fixed_model,
                                    certificate_digest, redundant_assembly)


@pytest.fixture(scope="module")
def small():
    return panel("Small",Fraction(3009,40))


def test_resources(small):
    i=small.inst
    assert replay(i,"PRE",prepare(i,51),{}).terminal=={("zp7","BEV"):51}
    with pytest.raises(InputError):
        replay(replace(i,budget=100),"PRE",prepare(i,52),{})
    with pytest.raises(InputError):
        replay(replace(i,budget=75),"PRE",prepare(i,51),{})


def test_storage_guard(small):
    i=small.inst
    assert len(redundant_assembly(i))==94
    with pytest.raises(InputError):
        redundant_assembly(replace(i,node_caps={**i.node_caps,"zp8":73999}))


@pytest.mark.parametrize("scenario,n", [("NR",0),("P_HIGH",51)])
def test_fixed(small,scenario,n):
    starts=prepare(small.inst,n)
    with gp.Env(empty=True) as env:
        env.setParam("OutputFlag",0)
        env.start()
        m=fixed_model(small,starts,scenario,env)
        assert set(m.data.inst.scenarios)=={scenario}
        assert m.model.SolCount==0
        pre={k[2:]:v for k,v in m.v.items() if k[:2]==("x","PRE")}
        assert starts.keys()<=pre.keys()
        assert all(v.LB==v.UB==starts.get(k,0) for k,v in pre.items())
        assert m.model.NumIntVars==m.model.NumVars
        m.model.dispose()


@pytest.mark.parametrize("fault",["joint","bound","policy","replay","partial","tamper","none"])
def test_mock_ingress(small,fault):
    key=policy_key(small,{})
    certs={w:dict(policy=key,scenario=w,independent=True,status="OPTIMAL",bound=0,otd=0,
                  verified=True,starts={},deliveries={},evidence=b"mock",
                  raw_sha256=hashlib.sha256(b"mock").hexdigest()) for w in small.inst.scenarios}
    c=certs["NR"]
    if fault=="partial": del certs["P_MED"]
    if fault=="joint": c["independent"]=False
    if fault=="bound": c["bound"]=1
    if fault=="policy": c["policy"]="other"
    if fault=="replay": c["otd"]=c["bound"]=1
    digests={w:certificate_digest(row) for w,row in certs.items()}
    if fault=="tamper": c["evidence"]=b"other"
    if fault=="none":
        assert set(policy_scores(small,{},certs,digests).values())=={0}
    else:
        with pytest.raises(InputError):
            policy_scores(small,{},certs,digests)


def test_difference():
    out=gains(dict(NR=10,P=5,T=9),dict(NR=13,P=10,T=8))
    assert (out["G_normal"],out["G_worst"],out["G_risk"])==(3,3,0)
    assert gains(dict(NR=10,P=5),dict(NR=13,P=6))["G_risk"]==-2
    with pytest.raises(InputError):
        gains(dict(NR=10,P=5),dict(NR=13,T=8))


def test_small_native_retained_matrix(small):
    """Same variable order, row order, coefficients, domains, bounds and objective."""
    from prefab_v301.direct_milp import Direct
    from prefab_v301_casea.model import Compact
    with gp.Env(empty=True) as env:
        env.setParam("OutputFlag",0)
        env.start()
        raw=Direct(small,env)
        compact=Compact(small,env)
        removed=[r for k,r in raw.rows.items() if compact.omitted(k)]
        assert len(removed)==122248 and raw.v.keys()==compact.v.keys()
        raw.model.remove(removed)
        raw.model.update()
        assert raw.model.Fingerprint==compact.model.Fingerprint
        assert raw.model.NumNZs==compact.model.NumNZs==1105052
        raw.model.dispose()
        compact.model.dispose()

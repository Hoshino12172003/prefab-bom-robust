"""No SDK import or optimization; projection, accounting and counterexamples."""
from fractions import Fraction as F
from itertools import product
import pytest
from prefab_b0_parametric.schema import Preparation,Policy,Costs,Charge,STATES
from prefab_b0_parametric.preparation import aggregate_feasible,jit_plan,replay,cost_ledger


@pytest.mark.parametrize('window',[19,20,21,22,23])
def test_projection_constructive_sufficiency_and_cost(window):
    spec=Preparation(window,4,3,2,F(20),(40,24,16))
    for c,t,o in product(range(5),repeat=3):
        pol=Policy(c,t,o)
        feasible=aggregate_feasible(spec,pol)
        if feasible:
            prepared=replay(spec,jit_plan(pol));n,p,f=pol.totals
            assert prepared.policy==pol
            assert prepared.exposure==dict(C=0,T=0,O=0,U=20*n,WIP=p,V=f)
            assert cost_ledger(Costs(F(1,4),F(1,10)),'P1',prepared)['total']==n+F(1,4)*p+F(1,10)*f
        else:
            with pytest.raises(ValueError):replay(spec,jit_plan(pol))


def test_time_cost_can_be_reaggregated_under_free_jit():
    spec=Preparation(22,3,3,3,F(100),(30,18,12))
    rates=dict(C=2,T=3,O=4,U=F(1,100),WIP=F(1,10),V=F(1,20))
    kinds=dict(C='NODE_HOLDING',T='NODE_HOLDING',O='NODE_HOLDING',U='TRANSIT_CAPITAL',WIP='WIP_CAPITAL',V='TRANSIT_CAPITAL')
    costs=Costs(F(1,4),F(1,10),tuple(Charge(k,rates[k],kinds[k]) for k in STATES))
    prepared=replay(spec,jit_plan(Policy(1,1,1)));n,p,f=prepared.totals
    assert cost_ledger(costs,'P2',prepared)['total']==(1+20*rates['U'])*n+(F(1,4)+rates['WIP'])*p+(F(1,10)+rates['V'])*f


def test_uniform_rate_counterexample():
    spec=Preparation(21,2,2,2,F(20),(20,12,8),production_rate=1)
    with pytest.raises(ValueError):replay(spec,jit_plan(Policy(0,2,0)))
    with pytest.raises(ValueError):aggregate_feasible(spec,Policy(0,2,0))


def test_joint_gain_not_monotonic_in_capacity():
    gains=[]
    for k in range(6):
        v=max(c+3*t for c in range(11) for t in range(k+1) if c+2*t<=10)
        gains.append(v-max(10,3*k))
    assert gains==[0,1,2,3,2,0]


def test_more_material_can_increase_absolute_risk_loss():
    loss=lambda n:min(n,10)-min(n,5)
    assert loss(5)==0 and loss(8)==3 and min(8,5)>=min(5,5)

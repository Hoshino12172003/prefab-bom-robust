from dataclasses import replace
from fractions import Fraction as F

import pytest
from prefab_auto_economics.prices import automotive, jit, ticks, HOLD, FIXED
from prefab_v301.adapter import InputError
from prefab_v301_v2.design import cases, prepare
from prefab_v301_v2.model import periodic, inputs, replay


@pytest.fixture(scope='module')
def base():
    return periodic.build()[1]


@pytest.mark.parametrize('name,scope',[('LFP75','assembly'),('LFP75','integrated'),
                                       ('NMC94','assembly'),('NMC94','integrated'),('historical','bridge')])
def test_prices(base,name,scope):
    d=inputs(base)
    cost=jit(name,scope)*51
    new=automotive(d,name,scope,F('0.1'),cost)
    i=new.inst
    assert new.identity()!=d.identity()
    assert i.scenarios==base.scenarios and i.orders==base.orders and i.pre_caps==base.pre_caps
    assert i.plan==base.plan and i.history==base.history and i.opening_lots==base.opening_lots
    for key,a in i.activities.items():
        assert replace(a,pre_cost=base.activities[key].pre_cost)==base.activities[key]
    x=prepare(i,51)
    assert replay(i,'PRE',x,{}).prep_cost==cost
    with pytest.raises(InputError,match='budget'):
        replay(replace(i,budget=cost-F(1,ticks(i))),'PRE',x,{})
    assert replay(d.inst,'PRE',x,{}).prep_cost==F('75.225')
    for annual in HOLD:
        for budget in FIXED:
            if annual==F('0.0737') and name!='historical' and budget:
                with pytest.raises(InputError,match='unsafe integer scaling'):
                    automotive(d,name,scope,annual,budget)
                continue
            candidate=automotive(d,name,scope,annual,budget).inst
            assert ticks(candidate)*budget<2**53
            assert candidate.holding['zp7','BEV']==cost/51*annual/365
    # Leave one completed module at T1 for one close.
    plan=prepare(i,1)
    del plan[-1,'battery-supplier_inv::zp7::BEV']
    v=cost/51-i.activities['battery-supplier_inv::zp7::BEV'].pre_cost
    assert replay(i,'PRE',plan,{}).prep_cost==v*(1+F(1,3650))


def test_isolation(base):
    for _,data,_ in cases(base):
        with pytest.raises(InputError,match='only unpriced'):
            automotive(data,'LFP75','assembly',F('0.1'),F(3))
    d=inputs(base)
    with pytest.raises(InputError):
        automotive(d,'LFP75','assembly',F('0.1'),52.277132)
    with pytest.raises(InputError):
        automotive(automotive(d,'LFP75','assembly',F('0.1'),F(1)),
                   'NMC94','assembly',F('0.1'),F(1))

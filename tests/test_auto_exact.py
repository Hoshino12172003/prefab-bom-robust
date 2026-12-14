from fractions import Fraction as F
from itertools import product

import pytest
from prefab_auto_economics.exact import columns, priced, RADIX
from prefab_auto_economics.prices import HOLD,FIXED,PACK,jit
from prefab_v301_v2.model import periodic,inputs,replay
from prefab_v301_v2.design import prepare
from prefab_v301.adapter import InputError


def encode(rows,x):
    carry=0
    result=[]
    for a,b,upper in rows:
        total=sum(c*n for c,n in zip(a,x))+carry
        slack=(b-total)%RADIX
        carry=(total+slack-b)//RADIX
        assert 0<=carry<=upper
        result.append(slack)
    return None if carry else tuple(reversed(result))


def test_integer_order():
    prices=[F(0),F(1001),F(999),F(10**18+17)]
    for b in [0,999,1000,2000,10**18+17,2*10**18]:
        scale,rows=columns(prices,[3]*4,F(b))
        valid=[]
        for x in product(range(4),repeat=4):
            cost=sum(a*n for a,n in zip(prices,x))
            s=encode(rows,x)
            assert (s is None)==(cost>b)
            if s is not None:
                valid.append((s,cost))
                assert sum(a*RADIX**j for j,a in enumerate(reversed(s)))==scale*(b-cost)
        assert [v for _,v in sorted(valid)]==sorted((v for _,v in valid),reverse=True)


@pytest.fixture(scope='module')
def original():
    return inputs(periodic.build()[1])


@pytest.mark.parametrize('name,scope',list(product(PACK,['assembly','integrated'])))
def test_repriced(original,name,scope):
    full=51*jit(name,scope)
    for rate,budget in product(HOLD,(*FIXED,full/2,full)):
        i=priced(original,name,scope,rate,budget).inst
        fees=[a.pre_cost for a in i.activities.values() if a.pre_cost is not None]+list(i.holding.values())
        scale,rows=columns(fees,[1385611]*len(fees),budget)
        assert max(max(a) for a,_,_ in rows)<RADIX
        if budget==full:
            assert replay(i,'PRE',prepare(i,51),{}).prep_cost==full
            less=priced(original,name,scope,rate,full-F(1,scale)).inst
            with pytest.raises(InputError,match='budget'):
                replay(less,'PRE',prepare(i,51),{})

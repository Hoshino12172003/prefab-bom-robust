"""Opt-in PRE overlay for A-BAL42-V2 only. No solver dispatch."""
from dataclasses import replace
from fractions import Fraction as F
from math import lcm

from prefab_v301_v2.model import KIT, RAW, RES, require, semantic_hash

# Pack price, module/pack assembly, integration (USD proxies).
PACK={'LFP75':(7164,96,440),'NMC94':(9052,112,449)}
HOLD=(F('0.0737'),F('0.1'),F('0.2'),F('0.3'))
FIXED=(F(0),F('37.6125'),F('75.225'))


def rates(name,scope):
    if name=='historical':
        require(scope=='bridge','historical comparison only')
        return F(1,20),F(1,200),F(1,4),F(1,8)
    require(name in PACK and scope in ('assembly','integrated'),'unknown price basis')
    p,a,i=PACK[name]
    make=a+(i if scope=='integrated' else 0)
    base=p-make
    trip=439*F('2.46')
    return F(1,20),trip/(30*20*base),F(make,base),trip/(24*base)


def jit(name,scope):
    buy,ship,make,send=rates(name,scope)
    return 20*(buy+ship)+make+send


def ticks(i):
    costs=[i.budget,*i.holding.values(),*(a.pre_cost for a in i.activities.values()
                                         if a.pre_cost is not None)]
    scale=lcm(*(v.denominator for v in costs))
    require(all(0<=v*scale<2**53 for v in costs),'unsafe integer scaling')
    return scale


def automotive(data,name,scope,annual,budget):
    i=data.inst
    require(i.case=='A' and i.experiment_id=='A-BAL42-V2' and len(i.orders)==3858
            and len(i.post_days)==65 and sum(o.quantity for o in i.orders.values())==84000,
            'only unpriced automotive V2')
    require(type(annual) is F and annual in HOLD and type(budget) is F and budget>=0,'exact prices')
    prices=rates(name,scope)
    activities=dict(i.activities)
    holding=dict(i.holding)
    seen=[]
    for key,a in i.activities.items():
        if a.uses and a.uses[0][0] in RES:
            r=a.uses[0][0]
            require(a.uses==((r,1),) and a.pre_cost is not None,'activity unit')
            seen.append(r)
            activities[key]=replace(a,pre_cost=prices[RES.index(r)])
    require([seen.count(r) for r in RES]==[3,3,1,1] and sorted(KIT.values())==[4,6,10],'battery route')
    buy,ship,make,send=prices
    for sku in KIT:
        holding[RAW[0],sku]=buy*annual/365
        holding[RAW[1],sku]=(buy+ship)*annual/365
    holding['battery-supplier_inv','BEV']=(20*(buy+ship)+make)*annual/365
    holding['zp7','BEV']=jit(name,scope)*annual/365
    key=semantic_hash([i.experiment_sha256,'landed_ACT365',name,scope,annual,prices,budget])
    updated=replace(i,activities=activities,holding=holding,budget=budget,
                    experiment_id=f'A-BAL42-V2/{name}/{scope}',experiment_sha256=key)
    ticks(updated)
    return replace(data,inst=updated)

"""Independent source checks, time cuts and adverse fixtures."""
from periodic import *
from prefab_v301.adapter import InputError
from prefab_v301_casea.evidence import source,cohorts,prepare
from fractions import Fraction

raw=source(C.data)
d,bom=cohorts(raw,C.data)
assert sum(d.values())==3003 and sorted(bom.values())==[4,6,10]
assert all(r[3]==0 for r in raw['products'])
assert not any('battery' in str(r) for k in ('max_flow_group_per_arc','max_flow_product_per_arc') for r in raw[k])
assert sorted(sum(r[-1] for r in raw['initial_flows'] if r[4]==t and r[3] in bom) for t in (46,53,60))==[8440,8480,18940]
u,b,cycle,starts,deliveries,loads=build()
root='battery-supplier_trans'
p='battery-supplier_prod'
j='battery-supplier_inv'
r=root+'->'+p
assert all(a.uses==((r,1),) for a in u.activities.values() if a.id.startswith(root+'::'))
assert [x for x in u.post_nominal_caps[r][:14] if x]==[2058]*2
assert 2058==294*7 and 490==70*7
assert sum(cycle[t,k] for t,k in cycle if k.startswith(root+'::'))==60060
assert all(loads[t,k]<=b.post_nominal_caps[k][t] for t,k in loads)
assert all(loads[t,r]==loads[t+14,r] for t in range(28))
assert sum(n for (t,k),n in cycle.items() if k.startswith(p+'::'))==3003
assert all(not starts.get((t,k),0) for t in range(42,65) for k in b.activities)
for q in (51,52):
    try:
        tr=replay(replace(b,budget=Fraction(1000)),'PRE',prepare(b,q),{})
        assert q==51 and tr.prep_cost==Fraction(3009,40)
    except InputError:
        assert q==52
for bad in (replace(b,opening_lots=()),replace(b,history=()),replace(b,scenarios=u.scenarios,post_nominal_caps=u.post_nominal_caps)):
    try:
        replay(bad,'POST',starts,deliveries,scenario='NR',protection={})
    except InputError as e: print('rejected:',e)
    else: raise AssertionError('unexpected feasible witness')

def cut(i,w,T):
    caps=i.scenarios[w].post_caps
    supply=Counter()
    for l in i.opening_lots+i.history: supply[l.day,l.state]+=l.quantity
    stock=Counter()
    kits=packed=shipping=due=miss=0
    for t in range(T):
        at=[supply[t,(p,s)]//n for s,n in bom.items()]
        assert len(set(at))==1 and all(supply[t,(p,s)]%n==0 for s,n in bom.items())
        kits+=at[0]*20
        if t>=20:
            assert caps['BUY@'+root][t-20]<=caps[r][t-20]
            kits+=caps['BUY@'+root][t-20]
        stock[j]+=supply[t,(j,'BEV')]+packed
        stock['zp7']+=supply[t,('zp7','BEV')]+shipping
        packed=min(kits//20,caps[p+'->'+j][t])
        kits-=20*packed
        shipping=min(stock[j],caps[j+'->zp7'][t])
        stock[j]-=shipping
        due+=d[61+t%14]
        miss=max(miss,due-stock['zp7'])
    return miss
rows=[]
for T in (14,28,42,56):
    v=expand(T)
    pooled=2297+2058*(T//7)//20
    loss=cut(v,'NR',T)
    rows.append(dict(T=T,demand=3003*T//14,pooled=pooled,quantity_gap=3003*T//14-pooled,
                     timing_gap=loss-(3003*T//14-pooled),cut=loss))
assert [x['cut'] for x in rows]==[1552,3709,6507,9304]
save('finite.csv',rows)
risk=[]
for w,s in b.scenarios.items():
    count=sum(n>s.post_caps[k][t] for (t,k),n in loads.items())
    risk.append(dict(event=w,overloaded_slots=count,loss_floor=cut(b,w,42),rhs=s.rhs_sha256))
    if not count:
        assert replay(b,'POST',starts,deliveries,scenario=w,protection={}).on_time==84000
save('risk.csv',risk)
print('source, budget, cycle, cut and replay checks passed')

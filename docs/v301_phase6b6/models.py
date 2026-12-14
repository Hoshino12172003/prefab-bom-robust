from collections import Counter
from dataclasses import replace
from fractions import Fraction
from itertools import product

from prefab_auto_economics.limited import var, split, OEM, MODULE, KIT, RAW, RES
from prefab_auto_economics.identify import B, C, S, inputs, priced
from prefab_auto_economics.pilot import periodic

SP = ('NR', 'S_MED', 'S_HIGH', 'P_MED', 'P_HIGH')
CASES = [('E6', d, cap, location) for d,cap,location in product((0,1),(0,1),'IF')]
CASES += [('E5', b, domain) for b,domain in product((4,6),('G','M','Strict','Open'))]
CASES += [('SP','Open')]


def technical(m, case):
    z = var(m, 'z', 3)
    bd = var(m, 'bd', 3)
    if case[0]=='E6':
        _, due, cap, loc = case
        ship = var(m, 'ship', cap)
        first = var(m, 'day0', 1-due)
        last = var(m, 'day1', 1)
        m.addConstr(ship <= int(loc=='I'))
        m.addConstr(first <= int(loc=='F'))
        m.addConstr(first+last <= int(loc=='F')+ship)
        m.addConstr(z == (first if due==0 else last))
        m.addConstr(bd == (1-due)*(1-first)+1-first-last)
        return [z,bd]
    _, b, domain = case
    g,a,h = [var(m,n,6) for n in 'GAH']
    cost = var(m,'cost',b)
    m.addConstr(cost == g+2*a+3*h)
    m.addConstr(g+a+2*h <= 6)
    if domain=='G':
        m.addConstr(a+h==0)
    if domain=='M':
        m.addConstr(g==0)
    if domain=='Strict':
        m.addConstr(g>=1)
        m.addConstr(a+h>=1)
    for j,(d,u,stock) in enumerate(((2,1,a),(3,2,h))):
        make = var(m,'make'+str(j),1)
        give = var(m,'give'+str(j),d)
        m.addConstr(u*make<=g)
        m.addConstr(give<=stock+make)
        m.addConstr(z<=give)
        m.addConstr(bd>=d-give)
    return [z,bd,cost]


def automotive(m):
    _,b,_,normal,_,_ = periodic.build()
    data = priced(inputs(b),'LFP75','assembly',Fraction(1,10),B)
    i = replace(data.inst,scenarios={w:b.scenarios[w] for w in SP})
    ns = [var(m,key,51) for key in 'RIF']
    m.addConstr(sum(ns)<=51)
    scale,digits = split(m,ns,C,[51]*3,B)
    assert scale==S and len(digits)==4
    due,orders,lots = Counter(),Counter(),Counter()
    for o in i.orders.values():
        orders[o.due]+=o.quantity
        if OEM in dict(o.required_inputs):
            assert dict(o.required_inputs)[OEM]==1
            due[o.due]+=o.quantity
    for l in i.opening_lots+i.history:
        lots[l.day,l.state]+=l.quantity
    assert sum(due.values())==9009 and orders==Counter({d:2000 for d in range(42)})
    z,bd = var(m,'z',84000),var(m,'bd',84000*65)
    for w,s in i.scenarios.items():
        c = s.post_caps
        arrivals = Counter()
        r,h,f = ns
        back = delay = ontime = 0
        for t in i.post_days:
            def new(key,ub):
                return var(m,f'{w}_{t}_{key}',ub)
            kits = {Fraction(lots[t,(RAW[1],sku)],u) for sku,u in KIT.items()}
            assert len(kits)==1 and next(iter(kits)).denominator==1
            buy = new('buy',min(c[RES[0]][t],c[RES[1]][t])//20 if t+20<65 else 0)
            make = new('make',c[RES[2]][t] if t<64 else 0)
            ship = new('ship',c[RES[3]][t] if t<64 else 0)
            arrivals[t+20,'r'],arrivals[t+1,'i'],arrivals[t+1,'f'] = buy,make,ship
            on,late = new('on',due[t]),new('late',9009)
            m.addConstr(late<=back)
            m.addConstr(on+late<=c['zp7->zp8'][t]-orders[t]+due[t])
            def end(key,expr):
                stock = m.addVar(vtype='I',name=f'{w}_{t}_{key}')
                m.addConstr(stock==expr)
                return stock
            r = end('R',r+int(kits.pop())+arrivals[t,'r']-make)
            h = end('I',h+lots[t,MODULE]+arrivals[t,'i']-ship)
            f = end('F',f+lots[t,OEM]+arrivals[t,'f']-on-late)
            back = end('back',back+due[t]-on-late)
            delay += back
            ontime += on
        m.addConstr(z<=74991+ontime)
        m.addConstr(bd>=delay)
    return [z,bd,*digits],i,normal

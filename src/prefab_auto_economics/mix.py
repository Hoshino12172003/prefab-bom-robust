from fractions import Fraction as F
from collections import Counter,deque
from .identify import C,B,OEM,MODULE,KIT,RAW,RES,inputs,priced,path,replay
from .limited import var,split,levels,require


def build(m,b,name):
    data=priced(inputs(b,'Strict Mixed' if name=='Strict' else 'Unrestricted'),
                'LFP75','assembly',F(1,10),B)
    i=data.inst
    ns=[var(m,key,51) for key in 'RIF']
    m.addConstr(sum(ns)<=51)
    m.addConstr(sum(ns)<=int(B/min(C)))
    if name=='Strict':
        present=[var(m,'use'+key,1) for key in 'RIF']
        for n,p in zip(ns,present):
            m.addConstr(n>=p)
        m.addConstr(sum(present)>=2)
    scale,digits=split(m,ns,C,[51]*3,B)
    orders=Counter()
    due=Counter()
    for o in i.orders.values():
        orders[o.due]+=o.quantity
        if OEM in dict(o.required_inputs):
            require(dict(o.required_inputs)[OEM]==1,'BOM')
            due[o.due]+=o.quantity
    require(orders==Counter({j:2000 for j in range(42)}) and sum(due.values())==9009,'fleet')
    z=var(m,'z',84000)
    bd=var(m,'bd',84000*65)
    receipts=Counter()
    for lot in i.opening_lots+i.history:
        receipts[lot.day,lot.state]+=lot.quantity
    for w,s in i.scenarios.items():
        caps=s.post_caps
        raw=module=oem=backlog=otd=delay=0
        arrivals=Counter()
        for t in i.post_days:
            def start(a,lim):
                return var(m,f'{w}_{t}_{a}',lim)
            incoming=[receipts[t,(RAW[1],sku)]//q for sku,q in KIT.items()]
            require(all(receipts[t,(RAW[1],sku)]==incoming[0]*q for sku,q in KIT.items()),'partial kit')
            inb=start('buy',min(caps[RES[0]][t],caps[RES[1]][t])//20 if t+20<65 else 0)
            make=start('make',caps[RES[2]][t] if t<64 else 0)
            ship=start('ship',caps[RES[3]][t] if t<64 else 0)
            arrivals[t+20,'raw']=inb
            arrivals[t+1,'pack']=make
            arrivals[t+1,'oem']=ship
            on=start('on',due[t])
            late=start('late',9009)
            m.addConstr(late<=backlog)
            m.addConstr(on+late+orders[t]-due[t]<=caps['zp7->zp8'][t])
            raw=raw+incoming[0]+arrivals[t,'raw']+(ns[0] if not t else 0)-make
            module=module+receipts[t,MODULE]+arrivals[t,'pack']+(ns[1] if not t else 0)-ship
            oem=oem+receipts[t,OEM]+arrivals[t,'oem']+(ns[2] if not t else 0)-on-late
            for stock in (raw,module,oem):
                m.addConstr(stock>=0)
            backlog=backlog+due[t]-on-late
            otd=otd+orders[t]-due[t]+on
            delay=delay+backlog
        m.addConstr(z<=otd)
        m.addConstr(bd>=delay)
    return (z,bd,scale,digits,C,B),data


def lift(i,x,normal):
    """Restore every BTO group and all component withdrawals; preserve the normal other branches."""
    prep=Counter()
    for j,key in enumerate('RIF',1):
        prep.update(path(i,j,x[key]))
    p=replay(i,'PRE',prep,{})
    assert levels(p.terminal)==[0,x['R'],x['I'],x['F']]
    starts={a:q for a,q in normal.items() if 'battery' not in a[1] and not i.activities[a[1]].order_id}
    groups={t:[] for t in i.post_days}
    for o in i.orders.values():
        groups[o.due].append(o)
    scores={}
    for w in i.scenarios:
        work=Counter(starts)
        delivered=Counter()
        waiting=deque()
        for t in i.post_days:
            def give(o,q):
                if q:
                    work[t,o.assembly]+=q
                    delivered[t,o.id]+=q
            buy=x[f'{w}_{t}_buy']
            for sku,q in KIT.items():
                work[t,'BUY@battery-supplier_trans:'+sku]=buy*q
                work[t,'battery-supplier_trans::battery-supplier_prod::'+sku]=buy*q
            work[t,'battery-supplier_prod::battery-supplier_inv::BEV']=x[f'{w}_{t}_make']
            work[t,'battery-supplier_inv::zp7::BEV']=x[f'{w}_{t}_ship']
            late=x[f'{w}_{t}_late']
            while late:
                o,q=waiting.popleft()
                v=min(q,late)
                give(o,v)
                late-=v
                if v<q:
                    waiting.appendleft((o,q-v))
            on=x[f'{w}_{t}_on']
            for o in groups[t]:
                if OEM not in dict(o.required_inputs):
                    give(o,o.quantity)
                    continue
                v=min(on,o.quantity)
                give(o,v)
                on-=v
                if v<o.quantity:
                    waiting.append((o,o.quantity-v))
            assert on==0
        trace=replay(i,'POST',+work,delivered,scenario=w,protection=p.terminal)
        scores[w]=[trace.on_time,trace.backlog_vehicle_days,trace.terminal_unfilled]
    return dict(pre=sorted(prep.items()),kits=levels(p.terminal),cost=str(p.prep_cost),scores=scores)

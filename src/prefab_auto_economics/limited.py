"""6B-2 restricted automotive pilot. No input from solver answers."""
from collections import Counter, deque
from fractions import Fraction as F
from itertools import product
from .exact import columns, RADIX, priced, gp
from .prices import jit
from prefab_v301_v2.model import inputs, KIT, RAW, RES, replay, require, levels
from prefab_v301_v2.design import prepare

OEM=('zp7','BEV')
MODULE=('battery-supplier_inv','BEV')
POLICIES=['Unrestricted','Raw-only','Intermediate-only','Finished-only']
EVENTS=['NR','S_MED','S_HIGH','P_MED','P_HIGH','T_MED','T_HIGH']


def var(m,name,n):
    return m.addVar(vtype='I',ub=n,name=name)


def split(m,x,prices,ub,B):
    scale,rows=columns(prices,ub,B)
    prev=0
    digits=[]
    for j,(coeff,b,limit) in enumerate(rows):
        slack=var(m,f's{j}',RADIX-1)
        carry=var(m,f'c{j}',limit) if j<len(rows)-1 else 0
        m.addConstr(gp.LinExpr(coeff,x)+slack+prev==b+RADIX*carry)
        digits.append(slack)
        prev=carry
    return scale,digits[::-1]


def tiny(m,case):
    # Cheap slow and fast alternatives, up to two jobs. Stress > 2**53.
    u=jit('NMC94','assembly')
    delta=F(1,326310000000000)
    prices=[u,u+delta,u+2*delta]
    B=[F(0),2*u-delta,2*u,2*u+3*delta, F('75.225')][case]
    x=[var(m,f'option{j}',2) for j in range(3)]
    m.addConstr(sum(x)<=2)
    z=var(m,'z',2)
    bd=var(m,'bd',4)
    # Two due today. Slow capacity returns after one day, remainder after two.
    m.addConstr(z<=x[1]+x[2])
    m.addConstr(bd>=2*(2-x[1]-x[2])-x[0])
    scale,digits=split(m,x,prices,[2]*3,B)
    return z,bd,scale,digits,prices,B


def enumerate_tiny(prices,B):
    candidates=[]
    for a,b,c in product(range(3),repeat=3):
        cost=sum(q*p for q,p in zip((a,b,c),prices))
        if a+b+c<=2 and cost<=B:
            candidates.append((-(b+c),4-2*(b+c)-a,cost))
    neg,bd,cost=min(candidates)
    return -neg,bd,cost


def path(i,k,n):
    if not n:
        return {}
    x=prepare(i,n)
    if k<=2:
        del x[-1,'battery-supplier_inv::zp7::BEV']
    if k==1:
        del x[-2,'battery-supplier_prod::battery-supplier_inv::BEV']
    return dict(x)


def automotive(m,b,k):
    B=F('37.6125') if k else F(0)
    data=priced(inputs(b,POLICIES[k]),'LFP75','assembly',F('0.1'),B)
    i=data.inst
    require(list(i.scenarios)==EVENTS and len(i.post_days)==65 and i.plan_mode=='UPPER','calendar')
    require(not i.pre_totals and not i.post_totals and not data.lifetime,'totals')
    cost=replay(i,'PRE',path(i,k,1),{}).prep_cost if k else jit('LFP75','assembly')
    n=var(m,'packs',51 if k else 0)
    scale,digits=split(m,[n],[cost],[51],B)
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
            raw=raw+incoming[0]+arrivals[t,'raw']+(n if not t and k==1 else 0)-make
            module=module+receipts[t,MODULE]+arrivals[t,'pack']+(n if not t and k==2 else 0)-ship
            oem=oem+receipts[t,OEM]+arrivals[t,'oem']+(n if not t and k==3 else 0)-on-late
            for stock in (raw,module,oem):
                m.addConstr(stock>=0)
            backlog=backlog+due[t]-on-late
            otd=otd+orders[t]-due[t]+on
            delay=delay+backlog
        m.addConstr(z<=otd)
        m.addConstr(bd>=delay)
    return (z,bd,scale,digits,[cost],B),data


def lift(i,k,x,normal):
    """Restore every BTO group and all component withdrawals; preserve the normal other branches."""
    prep=path(i,k,x['packs'])
    p=replay(i,'PRE',prep,{})
    assert sum(levels(p.terminal))==x['packs']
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

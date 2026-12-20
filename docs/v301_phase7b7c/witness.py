"""Deliberately structured BOM witness. No performance inference."""
from itertools import product, accumulate
from types import SimpleNamespace as NS
from verify_peaks import PeakRows, c, bounds
from prefab_v301.direct_input import START
from prefab_v301.lccg import Request


def test_switch():
    activities,orders,caps = {},{},{}
    days = range(7)
    def make(name,kind,lead,parts,target,capacity,owner=None):
        activities[name] = c.Activity(name,kind,lead,tuple(parts),((target,1),),
                                      ((name,1),),None,owner)
        caps[name] = capacity
    waves = {'A':(0,1,1,0,0),'B':(1,0,0,1,1)}
    for j,wave in waves.items():
        make('buy'+j,'purchase',0,[],('T',j),(6,)*7)
        make('make'+j,'processing',1,[(('T',j),2)],('T','M'+j),wave+(0,0))
        make('ship'+j,'transport',1,[(('T','M'+j),1)],('O','M'+j),(3,)*7)
    allowed = frozenset(('O','M'+j) for j in waves)
    due = (2,4,6)
    for t in due:
        oid = str(t)
        make(oid,'assembly',0,[(s,1) for s in sorted(allowed)],('F',oid),(3,)*7,oid)
        orders[oid] = NS(due=t,quantity=1,shipment=('F',oid))
    i = NS(activities=activities,states={a.outputs[0][0] for a in activities.values()},
           terminal=NS(allowed=allowed),orders=orders,history=(),opening_lots=(),
           post_days=days,scenarios={'shock':NS(post_caps=caps)})
    engine = PeakRows(NS(inst=i,clock=START))
    joint = engine.row('shock',1,{})
    assert joint.violation(1,3,{})==1 and joint.violation(1,4,{})==0
    assert len(joint.stock)==2
    print('two branches',joint)
    for tracks in [('normal',),('normal','shock')]:
        task = Request(tracks,(1,),(joint,))
        assert task.fixed is None and task.cuts[0].b==1
    paths = 0
    for a,b in product(range(3),repeat=2):
        stock = {('O','MA'):a,('O','MB'):b}
        arrivals = [[n,n]+[n+q for q in accumulate(w)] for n,w in zip((a,b),waves.values())]
        A = list(map(min,zip(*arrivals)))
        D = [sum(d<=t for d in due) for t in days]
        if not a+b:
            assert bounds(D,A,3,1)[3]==3
        valid = []
        for y in product(range(8),repeat=3):
            if any(sum(t<=d for t in y)>v for d,v in enumerate(A)):
                continue
            z = sum(t<=d for t,d in zip(y,due))
            bd = sum(max(0,t-d) for t,d in zip(y,due))
            assert joint.violation(z,bd,stock)<=0
            valid.append((z,bd))
        paths += len(valid)
        for z in range(4):
            row = engine.row('shock',z,stock)
            feas = [v for k,v in valid if k>=z]
            if not feas:
                assert row.b==0 and row.violation(z,0,stock)>0
            else:
                assert row.b==1 and row.violation(z,0,stock)==min(feas)
    print('BOM paths',paths)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    test_switch()

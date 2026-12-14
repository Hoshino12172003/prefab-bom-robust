"""No optimization. Upper bound even allowing fractional component mix across supplier days."""
from collections import Counter
from .limited import OEM,MODULE,RAW,RES,KIT
from prefab_v301_v2.model import periodic


def cuts(i,w,stock):
    caps=i.scenarios[w].post_caps
    received=Counter()
    due=Counter()
    for l in i.opening_lots+i.history:
        received[l.day,l.state]+=l.quantity
    for o in i.orders.values():
        if OEM in dict(o.required_inputs):
            due[o.due]+=o.quantity
    # Relax all protection to immediate OEM availability.
    supply=stock
    made=sent=parts=inv=demand=missing=bd=0
    for t in i.post_days:
        assert caps['zp7->zp8'][t]==2000
        parts+=sum(received[t,(RAW[1],s)] for s in KIT)
        if t>=20:
            parts+=caps[RES[0]][t-20]
        inv+=received[t,MODULE]+made
        supply+=received[t,OEM]+sent
        made=min(parts//20,caps[RES[2]][t])
        parts-=20*made
        sent=min(inv,caps[RES[3]][t])
        inv-=sent
        demand+=due[t]
        missing=max(0,missing-(2000 if t>=42 else 0),demand-supply)
        if t==41:
            ceiling=84000-missing
        bd+=missing
    return ceiling,bd


if __name__=='__main__':
    b=periodic.build()[1]
    for n in (0,35,36,37,38):
        print(n,{w:cuts(b,w,n) for w in b.scenarios})


"""Independent delivery assignment, day H denotes unfilled."""
from itertools import product, accumulate
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v301_phase7b7a'))
from bounds import bounds


def audit(dates,receipts):
    H = len(receipts)
    A = list(accumulate(receipts))
    D = [sum(d<=t for d in dates) for t in range(H)]
    plans = []
    for y in product(range(H+1),repeat=len(dates)):
        if all(sum(u<=t for u in y)<=a for t,a in enumerate(A)):
            plans.append((sum(u<=d for u,d in zip(y,dates)),
                          sum(max(0,u-d) for u,d in zip(y,dates)),y))
    Q = len(dates)
    Z = max(z for z,b,y in plans)
    rows = []
    for z in range(Z+1):
        actual,route = min((b,y) for k,b,y in plans if k>=z)
        upper,area,first,joint = bounds(D,A,Q,z)
        assert upper==Z and area<=first<=joint<=actual
        assert z!=Z or actual==joint
        rows.append((z,area,first,joint,actual,route))
    return rows


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    a = audit((0,2,3),(0,1,0,1))
    b = audit((0,2,4),(0,1,0,1,0))
    assert a[-1][1:5]==(3,3,4,4)
    assert b[1][3:5]==(3,4)
    print('z area first joint optimum delivery')
    for rows in [a,b]:
        print(*rows,sep='\n')

def chain_check():
    checked = 0
    for arrivals in product(range(2),repeat=5):
        A = list(accumulate(arrivals))
        for y in product(range(6),repeat=3):
            if any(sum(u<=t for u in y)>a for t,a in enumerate(A)):
                continue
            dates = (0,2,4)
            misses = sum(u>d for u,d in zip(y,dates))
            U = [sum(d<=t<u for d,u in zip(dates,y)) for t in range(5)]
            h = [sum(d<=t for d in dates)-a for t,a in enumerate(A)]
            assert misses+U[1]+U[3]>=h[0]+h[2]+h[4]
            checked += 1
    return checked


if __name__=='__main__':
    print('chain feasible pairs',chain_check())

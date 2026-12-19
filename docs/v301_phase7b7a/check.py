import csv
from collections import Counter
from itertools import accumulate,product
from pathlib import Path
from bounds import bounds

here = Path(__file__).resolve().parent


def construct(D,A):
    gap = [d-a for d,a in zip(D,A,strict=True)]
    peak = max(0,max(gap))
    missed = list(accumulate([max(0,h) for h in gap],max))
    future = list(accumulate(gap[::-1],max))[::-1]
    tickets = []
    prior = m = returned = used = bd = 0
    for t,(d,a,u,h) in enumerate(zip(D,A,missed,future)):
        timely = d-prior-(u-m)
        tickets.extend([t]*(u-m))
        late = min(u,peak-h)-returned
        assert timely>=0 and late>=0
        for _ in range(late):
            assert tickets.pop(0)<t
        used += timely+late
        assert used<=a
        bd += len(tickets)
        prior,m,returned = d,u,returned+late
    assert (D[-1]-m,bd)==bounds(D,A,D[-1])[::3]


def main():
    assert __debug__
    count = 0
    for changes in product(range(3),repeat=8):
        construct(list(accumulate(changes[:4])),list(accumulate(changes[4:])))
        count += 1
    print('constructed',count)
    groups = {}
    for r in csv.DictReader((here/'holdout.csv').open()):
        groups.setdefault((r['network'],r['prep']),[]).append(r)
    assert len(groups)==18
    for (net,p),rows in sorted(groups.items()):
        assert len({r['scenario'] for r in rows})==len(rows)==32
        lb = min(int(r['witness_z']) for r in rows)
        ub = min(int(r['z_upper']) for r in rows)
        print(net,p,lb,ub,sum(r['witness_z']==r['z_upper'] for r in rows))
    # Same total capacity but only B can use the unit at date zero.
    assert bounds([1,2],[1,2],2)[0]==2
    assert max(int(t<=0)+1 for t in (1,2))==1


if __name__=='__main__':
    main()

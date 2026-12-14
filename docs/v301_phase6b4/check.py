"""Static verification. Only integer arithmetic. No solver or source edits."""
import csv
import hashlib
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def threshold(q, base, caps, prices, demand):
    a, p, t = base
    N, K, L = caps
    cr, ci, cf = prices
    f = max(0, q-t)
    m = max(f, q-p)
    n = max(m, q-a)
    if q > demand or n > N or m > K or f > L:
        return None, None
    cost = cr*n+(ci-cr)*m+(cf-ci)*f
    pure = min((v for v, ok in [(cr*n, m == 0), (ci*n, f == 0 and n <= K),
                                (cf*n, n <= K and n <= L)] if ok), default=None)
    return cost, pure


def independent():
    tested = intervals = infinite = 0
    for N in range(5):
        triples = [(r,i,f) for r,i,f in product(range(N+1), repeat=3) if r+i+f <= N]
        for K in range(N+1):
            for L in range(K+1):
                for base in product(range(4), repeat=3):
                    a,p,t = base
                    for prices in [(1,1,1),(1,1,3),(1,2,2),(1,2,3),(2,5,9)]:
                        points = [(min(a+r+i+f,p+i+f,t+f),sum(c*x for c,x in zip(prices,(r,i,f))),
                                   sum(x>0 for x in (r,i,f))>=2)
                                  for r,i,f in triples if i+f<=K and f<=L]
                        for demand in (2,6):
                            pairs = []
                            for q in range(demand+2):
                                got = threshold(q,base,(N,K,L),prices,demand)
                                raw = [(c,mix) for value,c,mix in points if min(value,demand)>=q]
                                direct = (min((c for c,_ in raw),default=None),
                                          min((c for c,mix in raw if not mix),default=None))
                                assert got==direct
                                tested += 1
                                if got[0] is not None:
                                    pairs.append(got)
                            for budget in {c for _,c,_ in points}:
                                pure = max(min(v,demand) for v,c,m in points if c<=budget and not m)
                                mix = max((min(v,demand) for v,c,m in points if c<=budget and m),default=-1)
                                inside = any(lo<=budget and (hi is None or budget<hi) for lo,hi in pairs)
                                assert inside==(mix>pure)
                                intervals += 1
                            infinite += int(any(hi is None for _,hi in pairs))
    return tested, intervals, infinite


def historical():
    for directory in ('v301_phase6b2','v301_phase6b3'):
        for line in (HERE.parent/directory/'SHA256SUMS.txt').read_text().splitlines():
            assert hashlib.sha256((ROOT/line[66:]).read_bytes()).hexdigest()==line[:64]
    seen = set()
    with (HERE.parent/'v301_phase6b3/vectors.csv').open() as fp:
        for row in csv.DictReader(fp):
            r,i,f = x = tuple(int(row[k]) for k in 'RIF')
            n,m = sum(x),i+f
            assert min(x)>=0 and n<=51 and x not in seen
            seen.add(x)
            for event,otd,bd in [('S_HIGH',82993+n,10381-13*n),('P_HIGH',83372+m,19815-34*m),
                                 ('T_HIGH',83106+n,23796-30*n),('S_MED',83743+n,2056-8*n),
                                 ('NR',84000,0),('P_MED',84000,0),('T_MED',84000,0)]:
                assert int(row[event+'_OTD'])==otd and int(row[event+'_BD'])==bd
            assert min(82993+n,83372+m,83106+n)==82993+n
            assert max(10381-13*n,19815-34*m,23796-30*n)==23796-30*n
            assert min(83372+m,83106+n)==83106+n
    assert len(seen)==24804
    return len(seen)


if __name__=='__main__':
    print('historical_vectors',historical())
    print('target_checks budget_checks designs_with_unbounded_interval',*independent())

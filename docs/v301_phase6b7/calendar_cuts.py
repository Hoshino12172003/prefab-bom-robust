"""Symbolic cumulative service upper envelopes, no optimizer."""
import csv
import hashlib
from pathlib import Path

import numpy as np

D = Path(__file__).resolve().parent
INF = 10**9  # unreachable symbolic branch, never a solver coefficient
basis = ('constant','F','I+F','R+I+F')


def read(name, digest):
    path = D.parent / name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    with path.open() as f:
        return list(csv.DictReader(f))


def cuts(days):
    # Intercepts of min(const, b+F, c+I+F, d+R+I+F).
    x = y = e = np.array([0,INF,INF,INF])
    for t,row in enumerate(days):
        assert t == int(row['day'])
        a,b,c,p,h,d,slots = (int(row[k]) for k in 'cum_R cum_I cum_F make ship cum_due slots'.split())
        # Previous cumulative starts arrive today. A zero-length initial prefix is a cut too.
        z = np.array([INF,c+y[0],c+y[2],c+y[3]])
        e = np.minimum(e+slots,z)
        e[0] = min(e[0],d)
        yield d-e
        y = np.minimum(y+h,[INF,INF,b+x[0],b+x[3]])
        x = np.minimum(x+p,[INF,INF,INF,a])


def main():
    if not __debug__:
        raise RuntimeError('assertions required')
    cal = read('v301_phase6b5/calendar.csv','e348f91e6bf99a6210810d8370fd8f5a8d5a52fcc13e5ea88a460735e7c3e56c')
    vertices = np.array([[0,0,0,0],[0,0,0,51],[0,0,51,51],[0,51,51,51]])
    rows, curves = [], {}
    for w in dict.fromkeys(r['risk'] for r in cal):
        days = [r for r in cal if r['risk']==w]
        assert len(days)==65
        for t,r in enumerate(days):
            assert int(r['slots'])==(int(r['cum_due'])-(int(days[t-1]['cum_due']) if t else 0) if t<42 else 2000)
        curves[w] = np.array(list(cuts(days)))
        counts = []
        for t,line in enumerate(curves[w]):
            v = line-vertices
            winners = np.where((v==v.max(axis=1)[:,None]).all(axis=0))[0]
            counts.append(basis[winners[0]] if len(winners) else 'piecewise')
            rows.append([w,t,*(int(n) if n>-INF//2 else '' for n in line),counts[-1]])
        print(w,'day41',counts[41],'BD',sum(curves[w].max(axis=1)),{k:counts.count(k) for k in sorted(set(counts))})
    with (D/'daily_cuts.csv').open('w',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow(['risk','day','constant','minus_F','minus_IF','minus_RIF','dominant_subtrahend'])
        out.writerows(rows)
    data = read('v301_phase6b3/vectors.csv','90c485f2f113dc6a9aa10a4b1e7f646438b745098305c793be7710a9e5949967')
    assert len(data)==24804
    for start in range(0,len(data),512):
        block = data[start:start+512]
        r,i,f = np.array([[int(row[k]) for k in 'RIF'] for row in block]).T
        states = np.stack([0*r,f,i+f,r+i+f],axis=1)
        for w,curve in curves.items():
            loss = (curve[None,:,:]-states[:,None,:]).max(axis=2)
            actual = np.stack([84000-loss[:,41],loss.sum(axis=1),loss[:,-1]],axis=1)
            assert np.array_equal(actual,[[int(row[w+'_'+k]) for k in ('OTD','BD','end')] for row in block])
    print('historical matches',len(data)*len(curves))


if __name__=='__main__':
    main()

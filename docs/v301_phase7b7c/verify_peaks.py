"""Non-optimization crosschecks. Run with python -B verify_peaks.py."""
import csv
import sys
from itertools import accumulate, combinations_with_replacement, product
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]/'src'),str(HERE.parent/'v301_phase7b7a')]
from prefab_v301.multipeak import PeakRows, separate
from prefab_v301 import benchmark_c as c
from bounds import bounds, cascade


def exhaustive(H):
    cases = strict = paths = 0

    for due in combinations_with_replacement(range(H),3):
        D = [sum(d<=t for d in due) for t in range(H)]
        for inflow in product(range(3),repeat=H):
            A = list(accumulate(inflow))
            L = [max(0,d-a) for d,a in zip(D,A)]
            best = {}
            for y in product(range(H+1),repeat=3):
                if any(sum(u<=t for u in y)>a for t,a in enumerate(A)):
                    continue
                paths += 1
                cost = sum(max(0,t-d) for t,d in zip(y,due))
                for k in range(sum(t>d for t,d in zip(y,due)),4):
                    best[k] = min(cost,best.get(k,cost))
            assert min(best)==max(L)
            for k,opt in best.items():
                value,m,weights = separate(L,k)
                assert min(weights)>=0 and value==sum(w*v for w,v in zip(weights,L))-m*k==opt
                old = bounds(D,A,3,3-k)[3]
                assert value>=old
                strict += value>old
                cases += 1
    print(H,'days: routes, thresholds, strict',paths,cases,strict)
    assert separate([1,0,1,0,1],2)[0]==4
    # Three complete waves, dips lasting two days.
    assert separate([1,0,0,1,0,0,1],2)[0]==5
    try:
        separate([2],1)
    except ValueError:
        pass
    else:
        raise AssertionError('infeasible quota accepted')
    with (HERE.parent/'v301_phase7b6g/prefix.csv').open() as f:
        prefix = list(csv.DictReader(f))
    D,A,L = ([int(r[key]) for r in prefix] for key in ('due','reachable_relaxed','shortage'))
    V = sum(max(0,q-(L[t-1] if t else 0)) for t,q in enumerate(L))
    with (HERE/'u14_envelope.csv').open('w',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow(['K','z','old','new','gain'])
        for k in range(max(L),V+1):
            old = bounds(D,A,28000,28000-k)[3]
            new = separate(L,k)[0]
            out.writerow([k,28000-k,old,new,new-old])
    print('U14 fixed envelope',separate(L,1935))
    assert separate(L,1935)[0]==33280


def networks():
    with (HERE.parent/'v301_phase7b7a/holdout.csv').open() as f:
        records = list(csv.DictReader(f))
    assert len(records)==576
    classes = {k:dict(v,seed_base=v['seed_base']+20000) for k,v in c.SPEC['classes'].items()}
    with patch.dict(c.SPEC,classes=classes,dataset='C-holdout-7A'):
        for size,rep in product('SML',range(1,4)):
            row = c.draw(size,rep)
            row['id'] = 'H-'+row['id'][2:]
            base,_,_,ref,load = c.network(row)
            scenes,_ = c.shocks(row,base,load)
            data = c.compile_panel(base,scenes,32)
            i = data.inst
            engine = PeakRows(data)
            stocks = {'zero':{},'reference':c.replay(i,'PRE',ref,{}).terminal}
            D = [sum(o.quantity for o in i.orders.values() if o.due<=t) for t in i.post_days]
            records_i = [r for r in records if r['network']==row['id']]
            assert {r['identity'] for r in records_i}=={data.identity()}
            assert {(r['scenario'],r['prep']) for r in records_i}==set(product(i.scenarios,stocks))
            for r in records_i:
                w,p = r['scenario'],r['prep']
                supply = cascade(row,i.scenarios[w].post_caps,stocks[p],i.post_days)
                L = [max(0,d-a) for d,a in zip(D,supply)]
                assert max(L)==D[-1]-int(r['z_upper'])
                rises = sum(max(0,q-(L[t-1] if t else 0)) for t,q in enumerate(L))
                interior = range(max(L)+1,min(rises,D[-1]+1))
                improved = sum(separate(L,k)[0]>bounds(D,supply,D[-1],D[-1]-k)[3] for k in interior)
                old = int(r['joint'])
                new = separate(L,max(L))[0]
                assert old<=new
                zero = engine.row(w,D[-1],stocks[p])
                z = D[-1]-max(0,zero.violation(D[-1],0,stocks[p]) if not zero.b else 0)
                cut = engine.row(w,z,stocks[p])
                assert cut.b==1
                for other in records_i:
                    if other['scenario']==w:
                        for test in (zero,cut):
                            assert test.violation(int(other['witness_z']),int(other['witness_bd']),stocks[other['prep']])<=0
                yield dict(net=row['id'],w=w,prep=p,Q=D[-1],cascade_z=D[-1]-max(L),
                           interior=len(interior),improved=improved,old=old,new=new,resource_z=z,resource_bd=cut.violation(z,0,stocks[p]),
                           slope=-cut.z,credits=len(cut.stock))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    exhaustive(4)
    exhaustive(5)
    rows = list(networks())
    with (HERE/'network.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print('rows, strict, service, delay, credit',len(rows),sum(r['new']>r['old'] for r in rows),
        sum(r['resource_z']<r['Q'] for r in rows),sum(r['resource_bd']>0 for r in rows),
        sum(r['credits']>0 for r in rows))

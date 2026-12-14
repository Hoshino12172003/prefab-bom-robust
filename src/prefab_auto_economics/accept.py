"""Offline file-chain and independent automotive cut check. No dispatch."""
import csv
import json
from fractions import Fraction as F
from .pilot import OUT,DOC,ROOT,sha,POLICIES,periodic
from .bounds import cuts


def read(f):
    return json.loads((OUT/f).read_bytes())


def check():
    plan=json.loads((DOC/'plan.json').read_bytes())
    assert all(sha(ROOT/f)==h for f,h in plan['files'].items())
    assert read('start.json')['plan']==sha(DOC/'plan.json')
    assert read('gate.json')==dict(count=36,accepted=5)
    closing=read('closed.json')
    assert not closing['execution_authorized'] and closing['charged']==58 and closing['completed']==9
    b=periodic.build()[1]
    ledger=[]
    results=[]
    j=0
    for a,width in enumerate(plan['digits']):
        name='tiny'+str(a) if a<5 else POLICIES[a-5]
        p=None
        locks={}
        for level in ['z','bd',*(f's{t}' for t in reversed(range(width)))]:
            j+=1
            key=f'{j:02}'
            slot=read(key+'.slot')
            result=read(key+'.json')
            assert (slot['index'],slot['id'],slot['level'],slot['locks'],slot['parent'])==(j,name,level,locks,p)
            assert result['slot']==sha(OUT/(key+'.slot')) and result['log']==sha(OUT/(key+'.log'))
            assert f"0x{slot['matrix']%2**32:08x}" in (OUT/(key+'.log')).read_text()
            assert result['status']==2 and result['gap']==0
            assert all(abs(result[k]-result['value'])<=1e-7 for k in ['objective','bound','continuous_bound'])
            assert all(result['x'][k]==v for k,v in locks.items())
            locks[level]=result['value']
            p=sha(OUT/(key+'.json'))
            ledger.append([j,name,level,result['value'],result['bound'],result['gap'],
                           *result['residual'],result['seconds'],result['peakGB'],p])
        r=read(name+'.json')
        assert r['locks']==locks and r['parent']==p
        cost=F(r['spend'])
        B=F(slot['budget'])
        assert sum(locks[f's{t}']*1000**t for t in range(width))==(B-cost)*slot['scale']
        if a<5:
            assert list(map(str,[locks['z'],locks['bd'],cost]))==plan['expected'][a]
            continue
        n=sum(r['kits'])
        raw=1+F('35.998')/7068
        intermediate=raw+F(96,7068)
        unit=[1,raw*(1+F(2,3650)),intermediate*(1+F(1,3650)),intermediate+F('44.9975')/7068][a-5]
        assert n==min(51,int(B/unit)) and cost==unit*n
        assert r['kits']==[n if t==a-5 else 0 for t in range(4)]
        bounds={w:cuts(b,w,n) for w in b.scenarios}
        assert min(q for q,d in bounds.values())==locks['z']==min(v[0] for v in r['scores'].values())
        assert max(d for q,d in bounds.values())==locks['bd']==max(v[1] for v in r['scores'].values())
        if n:
            assert cuts(b,'S_HIGH',n-1)[0]<locks['z']
        results.append([name,str(B),n,locks['z'],locks['bd'],str(cost),float(cost),float(cost/B) if B else '',
                        sum(v[9] for v in ledger if v[1]==name)])
    assert j==58
    for file,header,rows in [('ledger','id case level optimum bound gap int_vio row_vio bound_vio seconds solver_peak_GB sha',ledger),
                             ('results','path budget packs OTD BD exact_cost cost utilization seconds',results)]:
        with (DOC/(file+'.csv')).open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(header.split())
            w.writerows(rows)
    print(closing,closing['time']-read('start.json')['time'],sum(v[9] for v in ledger))


if __name__=='__main__':
    check()

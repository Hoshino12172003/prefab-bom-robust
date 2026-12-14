"""Post-run audit and ex-post finite identities. No dispatch."""
import csv
import json
from fractions import Fraction as F
from collections import Counter
from .identify import D,ROOT,EVENTS,C,S,plans,prepare_data,periodic,write,OEM,RAW,KIT
from .pilot import sha

RUN=D/'run'


def read(name):
    return json.loads((RUN/name).read_bytes())


def check():
    scope=read('scope.json')
    assert all(sha(ROOT/p)==h for p,h in scope['files'].items())
    b=periodic.build()[1]
    calendars=prepare_data(b)
    # Max raw backlog just before processing: cumulative arrivals minus previous
    # completions is monotone in initial raw. Upper bound all packs by all inputs.
    high=0
    for daily in calendars.values():
        raw=51
        for a,_,_,p,_,_,_ in daily:
            raw+=a
            high=max(high,raw)
            raw-=min(raw,p)
        assert 51+sum(a+b0+c for a,b0,c,*_ in daily)<b.state_caps[OEM]
    assert 20*high<b.node_caps[RAW[1]]
    assert all(high*q<b.state_caps[RAW[1],sku] for sku,q in KIT.items())
    with (D/'vectors.csv').open() as f:
        count=0
        for (r,i,o),row in zip(plans(),csv.DictReader(f),strict=True):
            assert (r,i,o)==tuple(int(row[k]) for k in 'RIF')
            n=r+i+o
            j=i+o
            expected=[(84000,0),(83743+n,2056-8*n),(82993+n,10381-13*n),(84000,0),
                      (83372+j,19815-34*j),(84000,0),(83106+n,23796-30*n)]
            for w,(q,bd) in zip(EVENTS,expected):
                assert (q,bd,0)==tuple(int(row[w+'_'+k]) for k in ('OTD','BD','end'))
            count+=1
    assert count==24804
    write('thresholds.csv','count Raw Intermediate Finished Strict_min',
          ([n,*(str(n*c) for c in C),str((n-1)*C[0]+C[1]) if n>=2 else 'NA'] for n in range(52)))
    ledger=[]
    for name,offset in [('Open',0),('Strict',6)]:
        parent=None
        locks={}
        for j,v in enumerate(['z','bd','s3','s2','s1','s0'],1):
            k=f'{offset+j:02}'
            a=read(k+'.slot')
            t=read(k+'.json')
            assert a['parent']==parent and a['locks']==locks and a['level']==v and a['name']==name
            assert t['log']==sha(RUN/(k+'.log')) and t['slot']==sha(RUN/(k+'.slot'))
            assert f"0x{a['matrix']%2**32:08x}" in (RUN/(k+'.log')).read_text()
            assert t['status']==2 and t['gap']==0 and abs(t['bound']-t['value'])<=1e-7
            locks[v]=t['value']
            parent=sha(RUN/(k+'.json'))
            ledger.append([k,name,v,t['value'],t['bound'],t['gap'],*t['residual'],t['seconds'],t['peakGB'],parent])
        record=read(name+'.json')
        assert record['parent']==parent and record['locks']==locks
        assert F(record['cost'])==sum(q*p for q,p in zip(record['kits'][1:],C))
    closing=read('closed.json')
    assert not closing['execution_authorized'] and closing['done']==2 and closing['calls']==12
    write('ledger.csv','call policy level value bound gap integer row variable seconds peakGB sha',ledger)
    print(count,high,closing,closing['end']-scope['start'],sum(r[9] for r in ledger))


if __name__=='__main__':
    check()

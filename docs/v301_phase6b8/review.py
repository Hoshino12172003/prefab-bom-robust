"""Offline certificate verification and independent stress checks. No solver."""
import csv
import json
import sys
from itertools import product
from audit import D, OLD, sha, stocks, tasks


def calendar():
    import numpy as np
    path = OLD.parent/'v301_phase6b5/calendar.csv'
    assert sha(path)=='e348f91e6bf99a6210810d8370fd8f5a8d5a52fcc13e5ea88a460735e7c3e56c'
    rows = list(csv.DictReader(path.read_text().splitlines()))
    cuts = list(csv.DictReader((OLD/'daily_cuts.csv').read_text().splitlines()))
    R,I,F = np.array([(r,i,f) for r in range(52) for i in range(52-r) for f in range(52-i-r)]).T
    assert len(rows)==len(cuts)==455
    for row,c in zip(rows,cuts):
        assert (row['risk'],row['day'])==(c['risk'],c['day'])
        if int(row['day'])==0:
            r,i,f = R.copy(),I.copy(),F.copy()
            previous = [0]*4
            made = sent = debt = 0
        current = [int(row[k]) for k in ['cum_R','cum_I','cum_F','cum_due']]
        a,b,h,q = [x-y for x,y in zip(current,previous)]
        previous = current
        r=r+a
        i=i+b+made
        f=f+h+sent
        made=np.minimum(r,int(row['make'])) if int(row['day'])<64 else 0
        sent=np.minimum(i,int(row['ship'])) if int(row['day'])<64 else 0
        give=np.minimum(f,np.minimum(debt+q,int(row['slots'])))
        debt=debt+q-give
        r,i,f=r-made,i-sent,f-give
        upper = np.maximum.reduce([int(c[k])-n for k,n in zip(
            ['constant','minus_F','minus_IF','minus_RIF'],[0*F,F,I+F,R+I+F]) if c[k]])
        assert np.array_equal(debt,upper)
    print('calendar states',len(rows)*len(R))


def shared():
    # Each conversion is a token assigned to a product or deliberately unused.
    num=0
    for cal in product(list(product(range(3),repeat=3)),repeat=2):
        def actions(k,a,b):
            return {(y.count(1),y.count(2)) for y in product(range(3),repeat=k)
                    if y.count(1)<=a and y.count(2)<=b}
        opts = list(product(*(actions(*s) for s in cal)))
        for g,a,b in stocks:
            for d,e in product(range(1,4),repeat=2):
                u,v=max(0,d-a),max(0,e-b)
                outcomes={(min(i,u)+min(j,v),min(i+l,u)+min(j+r,v))
                          for (i,j),(l,r) in opts if i+j+l+r<=g}
                def rank(days):
                    return min([g]+[u*left+v*right+sum(min(k,x*(1-left)+y*(1-right))
                        for k,x,y in days) for left,right in product((0,1),repeat=2)])
                pair=rank(cal[:1]),rank(cal)
                assert pair in outcomes and all(s<=pair[0] and t<=pair[1] for s,t in outcomes)
                num+=1
    print('shared prefix checks',num)


def review():
    run=D/'run'
    load=lambda p: json.loads(p.read_bytes())
    plan=D/'manifest.json'
    s=load(plan)['scope']
    assert s['cases']==json.loads(json.dumps(list(tasks())))
    assert all(sha(D.parents[1]/p)==digest for p,digest in s['hashes'].items())
    assert load(run/'session.json')['plan']==sha(plan)
    close=load(run/'closed.json')
    assert close['execution_authorized'] is False
    assert close['calls']==close['certified']==len(s['order'])==len(list(run.glob('*.slot')))==20
    ledger=[]
    for j,(i,name) in enumerate(s['order'],1):
        case=s['cases'][i]
        if name=='OTD':
            parent=None
            locks={}
        base=run/f'{j:02}'
        record=base.with_suffix('.json')
        slot=base.with_suffix('.slot')
        log=base.with_suffix('.log')
        a,r=load(slot),load(record)
        assert r['status']==2 and r['slot']==sha(slot) and r['log']==sha(log)
        assert 'Optimal solution found' in log.read_text()
        assert a['plan']==sha(plan) and a['parent']==parent and a['locks']==locks
        assert a['case']==i and a['level']==name
        z=r['solution']
        assert z['gap']==0 and z['residual'][0]<=1e-9 and max(z['residual'])<=1e-8
        x={k:round(v) for k,v in z['x'].items()}
        assert min(x.values())>=0 and all(abs(x[k]-v)<=1e-9 for k,v in z['x'].items())
        assert x[name]==case['target'][len(locks)] and all(x[k]==v for k,v in locks.items())
        assert max(abs(z[k]-x[name]) for k in ['value','bound','unrounded'])<=1e-7
        g,m,n=[x[k] for k in 'gab']
        assert g+m+n<=4 and x['cost']==g+2*(m+n)
        if case['fixed']:
            assert [g,m,n]==case['fixed']
        else:
            assert x['cost']<=4 and {'Open':True,'Strict':g*(m+n)>0,'Dedicated':not g,'G':not m+n}[case['domain']]
        perf=[]
        for w,cal in enumerate(case['tracks']):
            raw=g
            stock=[m,n]
            backlog=[2,2]
            days=0
            for t in (0,1):
                prefix=f'{w}{t}'
                units=0
                for item in (0,1):
                    key=prefix+str(item)
                    make=x['m'+key]
                    assert make<=cal[t+2]
                    units+=make
                    stock[item]+=make-x['d'+key]
                    backlog[item]-=x['d'+key]
                    assert (stock[item],backlog[item])==(x['e'+key],x['u'+key])
                raw-=units
                assert raw==x['g'+prefix] and units<=cal[t]
                if not t:
                    on=4-sum(backlog)
                days+=sum(backlog)
            perf.append((on,days))
        assert min(o for o,h in perf)==x['OTD'] and max(h for o,h in perf)<=x['BD']
        if name!='OTD':
            assert x['BD']==max(h for o,h in perf)
        locks[name]=x[name]
        if len(locks)==len(case['target']):
            assert [g,m,n] in case['allowed']
        parent=sha(record)
        ledger.append([j,i,case['domain'],name,x[name],z['bound'],z['gap'],*z['residual'],g,m,n,perf,r['seconds'],r['peakGB'],parent])
    if sys.argv[1:]==['export']:
        with (D/'ledger.csv').open('x',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('id model domain level value bound gap int row var g a b joint_return seconds peakGB sha256'.split())
            w.writerows(ledger)
    print('checks',len(ledger),'max residual',max(max(row[7:10]) for row in ledger),'seconds',sum(row[-3] for row in ledger))


if __name__=='__main__':
    review()
    calendar()
    shared()

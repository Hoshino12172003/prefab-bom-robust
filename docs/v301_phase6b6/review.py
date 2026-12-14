"""Read-only certificate checker. Does not import solver libraries."""
import json
import csv
import sys
from hashlib import sha256
from fractions import Fraction
from pathlib import Path
from reference import D, expected, check_technical, SCALE, CAP

assertions = __debug__
if not assertions:
    sys.exit('Require assertions')
run = D/'run'
load = lambda p: json.loads(p.read_bytes())
sha = lambda p: sha256(p.read_bytes()).hexdigest()
manifest = D/'manifest.json'
m = load(manifest)
assert load(run/'session.json')['manifest']==sha(manifest)
assert all(sha(Path(p))==v for p,v in m['scope']['files'].items())
closed = load(run/'closed.json')
assert closed['calls']==closed['certified']==len(list(run.glob('*.slot')))==46
assert closed['execution_authorized'] is False
previous = None
records = []
for j,task in enumerate(m['scope']['order'],1):
    stem = run/f'{j:02}'
    p = stem.with_suffix('.json')
    r = load(p)
    sl = stem.with_suffix('.slot')
    a = load(sl)
    assert a['case']+[a['level']]==task and a['manifest']==sha(manifest)
    if a['case']!=previous:
        previous = a['case']
        parent,locks = None,{}
        ans = expected(previous)
    assert a['parent']==parent and locks==a['locks']
    assert sha(sl)==r['slot'] and sha(stem.with_suffix('.log'))==r['log']
    parent = sha(p)
    z = r['result']
    assert r['status']==2 and z['gap']==0
    assert z['residual'][0]<=1e-9 and max(z['residual'])<=1e-8
    x = {k:round(v) for k,v in z['x'].items()}
    assert all(x[k]>=0 and abs(v-x[k])<=1e-9 for k,v in z['x'].items())
    assert all(x[k]==v for k,v in locks.items())
    value = x[a['level']]
    assert value==ans[len(locks)] and all(abs(z[k]-value)<=1e-7 for k in ('objective','bound','unrounded'))
    locks[a['level']] = value
    if task[0]=='SP':
        lift = load(stem.with_suffix('.lift'))
        rr,ii,ff = (x[k] for k in 'RIF')
        assert lift['kits']==[0,rr,ii,ff] and rr+ii+ff<=51
        ticks = sum(Fraction(c)*x[k]*SCALE for k,c in zip('RIF',m['scope']['prices']))
        assert ticks==Fraction(lift['cost'])*SCALE==CAP-sum(x[f's{h}']*1000**h for h in range(4))
        assert set(lift['scores'])==set(m['scope']['panel'])
        assert min(y[0] for y in lift['scores'].values())==x['z']
        assert max(y[1] for y in lift['scores'].values())<=x['bd']
        for w,score in lift['scores'].items():
            due = back = ontime = days = 0
            with (D.parent/'v301_phase6b5/calendar.csv').open() as stream:
                for row in csv.DictReader(stream):
                    if row['risk']!=w:
                        continue
                    t = int(row['day'])
                    get = lambda name: x[f'{w}_{t}_{name}']
                    on,late = get('on'),get('late')
                    assert on<=int(row['cum_due'])-due and late<=back and on+late<=int(row['slots'])
                    due = int(row['cum_due'])
                    ontime += on
                    back = get('back')
                    assert get('make')<=int(row['make']) and get('ship')<=int(row['ship'])
                    if t==0:
                        arrivals = [rr,ii,ff]
                        consumed = [0,0,0]
                    if t<20:
                        historical = int(row['cum_R'])
                        potential = historical
                    else:
                        assert x[f'{w}_{t-20}_buy']<=int(row['cum_R'])-potential
                        potential = int(row['cum_R'])
                    if t>=45:
                        assert get('buy')==0
                    for h,(name,lag,take) in enumerate([('buy',20,'make'),('make',1,'ship'),('ship',1,None)]):
                        if t>=lag:
                            arrivals[h]+=x[f'{w}_{t-lag}_{name}']
                        consumed[h]+=get(take) if take else on+late
                        external = int(row['cum_'+'RIF'[h]]) if h else historical
                        assert consumed[h]+get('RIF'[h])==arrivals[h]+external
                    assert due-consumed[2]==back
                    days += back
            assert [74991+ontime,days,back]==score
        if j>41:
            assert (rr,ii,ff)==(7,30,0) and max(y[1] for y in lift['scores'].values())==18795
    else:
        check_technical(previous,x)
    records.append([j,*['/'.join(map(str,previous)),a['level'],value,z['bound'],z['gap'],*z['residual'],r['seconds'],r['peakGB'],parent]])
assert len(records)==46
print('certified',len(records),'seconds',sum(r[-3] for r in records),'peakGB',max(r[-2] for r in records),
      'max residuals',[max(row[j] for row in records) for j in (6,7,8)])
print(lift['scores'],lift['cost'])
if sys.argv[1:]==['export']:
    with (D/'ledger.csv').open('x',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('id case objective value bound gap integer row variable seconds peakGB sha256'.split())
        w.writerows(records)

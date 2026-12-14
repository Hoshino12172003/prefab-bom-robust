"""Independent finite checks. No model builder or optimizer."""
import csv
from itertools import product
from pathlib import Path

D = Path('docs/v301_phase6b6')
SCALE = 25798200000
CAP = 970334797500


def expected(case):
    if case[0]=='E6':
        _,due,cap,loc = case
        arrival = 0 if loc=='F' else 1 if cap else 2
        return [int(arrival<=due),max(0,arrival-due)]
    if case[0]=='E5':
        _,budget,domain = case
        feasible = []
        for g,a,b in product(range(7),repeat=3):
            spend = g+2*a+3*b
            if spend>budget or g+a+2*b>6:
                continue
            if domain=='Strict' and not(g and a+b) or domain=='G' and a+b or domain=='M' and g:
                continue
            A = min(2,a+int(g>0))
            H = min(3,b+int(g>=2))
            feasible.append((-min(A,H), max(2-A,3-H),spend))
        z,d,c = min(feasible)
        return [-z,d,c]
    with (D.parent/'v301_phase6b3/vectors.csv').open() as f:
        scenarios = ['NR','S_MED','S_HIGH','P_MED','P_HIGH']
        rows = [( -min(int(x[w+'_OTD']) for w in scenarios),
                  max(int(x[w+'_BD']) for w in scenarios),int(x['ticks']),
                  tuple(int(x[k]) for k in 'RIF')) for x in csv.DictReader(f)]
    assert len(rows)==24804
    viable = [r for r in rows if r[2]<=CAP]
    z,d,c,y = min(viable)
    assert [r[3] for r in viable if r[:2]==(z,d)]==[y]==[(7,30,0)]
    assert sum(r[0]==z for r in viable)==342
    return [-z,d,*[(CAP-c)//1000**j%1000 for j in (3,2,1,0)]]


def check_technical(case,x):
    if case[0]=='E6':
        _,due,cap,loc = case
        assert 0<=x['ship']<=min(cap,int(loc=='I'))
        assert x['day0']<=min(1-due,int(loc=='F'))
        assert x['day0']+x['day1']<=int(loc=='F')+x['ship']
        assert x['z']==x['day'+str(due)]
        assert x['bd']==sum(1-x['day0']-t*x['day1'] for t in range(due,2))
        return
    g,a,h = (x[k] for k in 'GAH')
    assert {'G':a+h==0,'M':g==0,'Open':True,'Strict':g>0 and a+h>0}[case[2]]
    assert g+a+2*h<=6 and g+2*a+3*h==x['cost']<=case[1]
    for j,n in enumerate((a,h)):
        y = x['make'+str(j)]
        q = x['give'+str(j)]
        assert y<=1 and y*(1+j)<=g and q<=min(2+j,n+y)
        assert x['z']<=q and x['bd']>=2+j-q

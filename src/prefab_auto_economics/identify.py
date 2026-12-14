"""Independent fixed-path exact resource envelope, no solver."""
import csv
from collections import Counter
from fractions import Fraction as F
from math import lcm
from .limited import OEM,MODULE,RES,KIT,RAW,EVENTS,path,priced,inputs,replay
from prefab_v301_v2.model import ROOT,periodic,PANELS

D=ROOT/'docs/v301_phase6b3'
B=F('37.6125')
R=1+F('35.998')/7068
I=R+F(96,7068)
C=(R*(1+F(2,3650)),I*(1+F(1,3650)),I+F('44.9975')/7068)
S=lcm(B.denominator,*(c.denominator for c in C))
DOM=('Raw','Intermediate','Finished','Open','Strict')


def write(file,header,rows):
    with (D/file).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)


def plans():
    for r in range(52):
        for i in range(52-r):
            for f in range(52-r-i):
                yield r,i,f


def domains(x):
    return [*(j for j,n in enumerate(x) if sum(x)==n),3,*([4] if sum(n>0 for n in x)>1 else [])]


def budgets():
    a={'zero':F(0),'low':B,'high':F('75.225'),'36F':36*C[2]}
    for label,b in zip(('37R','36R1I','37I','37F'),(37*C[0],36*C[0]+C[1],37*C[1],37*C[2])):
        a[label+'-tick']=b-F(1,S)
        a[label]=b
    return a


def prepare_data(b):
    data=priced(inputs(b),'LFP75','assembly',F('0.1'),F('75.225'))
    i=data.inst
    for k in range(3):
        for n in range(52):
            assert replay(i,'PRE',path(i,k+1,n),{}).prep_cost==n*C[k]
    orders=Counter()
    due=Counter()
    for o in b.orders.values():
        orders[o.due]+=o.quantity
        if OEM in dict(o.required_inputs):
            due[o.due]+=o.quantity
    assert sum(due.values())==9009 and orders==Counter({t:2000 for t in range(42)})
    receipts=Counter()
    for lot in b.history+b.opening_lots:
        receipts[lot.day,lot.state]+=lot.quantity
    calendars={}
    for w in EVENTS:
        c=b.scenarios[w].post_caps
        daily=[]
        for t in range(65):
            raw=[receipts[t,(RAW[1],s)]//n for s,n in KIT.items()]
            assert len(set(raw))==1 and all(receipts[t,(RAW[1],s)]==raw[0]*n for s,n in KIT.items())
            q=min(c[RES[0]][t-20],c[RES[1]][t-20])//20 if t>=20 else 0
            assert c['zp7->zp8'][t]==2000
            daily.append((raw[0]+q,receipts[t,MODULE],receipts[t,OEM],c[RES[2]][t],
                          c[RES[3]][t],due[t],2000-orders[t]+due[t]))
        calendars[w]=daily
    return calendars


def score(x,calendar):
    r,i,f=x
    made=sent=miss=back=bd=0
    for t,(a,b,c,p,h,d,slots) in enumerate(calendar):
        r+=a
        i+=b+made
        f+=c+sent
        made=min(r,p) if t<64 else 0
        sent=min(i,h) if t<64 else 0
        r-=made
        i-=sent
        on=min(d,f)
        late=min(f-on,slots-on,back)
        f-=on+late
        miss+=d-on
        back+=d-on-late
        bd+=back
    return 84000-miss,bd,back


def calculate():
    b=periodic.build()[1]
    calendars=prepare_data(b)
    vectors=list(plans())
    assert len(set(vectors))==len(vectors)==24804
    costs=[sum(n*int(p*S) for n,p in zip(x,C)) for x in vectors]
    tabs={w:[score(x,calendars[w]) for x in vectors] for w in EVENTS}
    write('vectors.csv','R I F ticks '+' '.join(w+'_'+v for w in EVENTS for v in ('OTD','BD','end')),
          ((*x,costs[j],*(n for w in EVENTS for n in tabs[w][j])) for j,x in enumerate(vectors)))
    write('equal.csv','count layer cost scenario OTD BD end',
          ((sum(x),DOM[k],str(F(costs[j],S)),w,*tabs[w][j]) for j,x in enumerate(vectors)
           for k in domains(x) if k<3 for w in EVENTS))
    sets=[[] for _ in DOM]
    for j,x in enumerate(vectors):
        for k in domains(x):
            sets[k].append(j)
    results=[]
    comparisons=[]
    for panel,events in PANELS.items():
        v=[(-min(tabs[w][j][0] for w in events),max(tabs[w][j][1] for w in events),costs[j])
           for j in range(len(vectors))]
        for label,cap in sorted(budgets().items(),key=lambda p:p[1]):
            opt={}
            for k,ids in enumerate(sets):
                group=[j for j in ids if costs[j]<=cap*S]
                base=[panel,label,str(cap),DOM[k],len(group)]
                if not group:
                    results.append(base+['INFEASIBLE']+['']*9)
                    continue
                best=min(v[j] for j in group)
                opt[k]=best
                counts=[sum(v[j][:a]==best[:a] for j in group) for a in (1,2,3)]
                y=[vectors[j] for j in group if v[j]==best]
                results.append(base+['EXACT',-best[0],best[1],str(F(best[2],S)),*counts,*min(y)])
            assert opt[3]==min(opt.values())
            pure=min(opt[j][0] for j in range(3))
            ties=['|'.join(DOM[j] for j in (0,1,2,4) if j in opt and opt[j][:a]==opt[3][:a])
                  for a in (1,2,3)]
            comparisons.append([panel,label,float(cap),pure-opt[3][0],
                                pure-opt[4][0] if 4 in opt else 'NA',*ties])
    write('domains.csv','panel budget_id budget domain feasible status OTD BD spend L1_count L2_count L3_count R I F',results)
    write('ties.csv','panel budget_id budget open_gain strict_gain L1 L2 L3',comparisons)
    for j,k in enumerate(DOM[:3]):
        r=next(a for a in results if a[:2]==['ALL','low'] and a[3]==k)
        assert r[6:8]==[[83030,22686],[83029,22716],[83029,22716]][j]
    print('folded',len(results),S)


if __name__=='__main__':
    calculate()

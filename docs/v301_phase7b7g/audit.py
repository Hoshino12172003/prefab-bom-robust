"""Read-only replay of the two 7E batches. No model construction."""
import ast
from math import lcm
import csv
import hashlib
import json
import sys
from collections import Counter
from fractions import Fraction
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'v301_phase7b7d'))
from panels import panel
from pooled import compile_bound
from candidate import Resources, Separator, replay, ceil


def num(x):
    return Fraction(*x['rational']) if isinstance(x,dict) else x


def diagnostic(data):
    i = data.inst
    assert not i.opening_lots and not i.history
    old = Resources(i)
    peak = Separator(data,'BM',lambda e:None)
    prod = {a.outputs[0][0]:a for a in i.activities.values()}
    dist = {}

    def visit(s,d):
        if dist.get(s,d+1)<=d:
            return
        dist[s] = d
        for child,n in prod[s].inputs:
            visit(child,d+prod[s].lead)

    for o in i.orders.values():
        visit(o.shipment,0)

    @cache
    def rows(w):
        caps = i.scenarios[w].post_caps
        return [(t,r,h,gap,[(s,n) for s,n in c if dist.get(s,t+1)<=t],
                 sorted(((q,n) for (d,q),n in groups.items()),reverse=True))
                for t,r,h,E,end,c,groups in old.rows if h==1
                and (gap:=E-sum(caps[r][:end]))>0]

    def check(w,z,b,x):
        legacy = old.first(w,z,b,x) or old.first(w,z,b,x,True)
        c = peak.row(w,peak.profile(w,x),old.demand-z)
        prior = bool(c and c.violation(z,b,x)>0)
        daily = [0]*len(i.post_days)
        cause = ['']*len(daily)
        for t,r,h,gap,credit,groups in rows(w):
            need = gap-sum(v*x.get(s,0) for s,v in credit)
            loss = 0
            for q,n in groups:
                if need<=0:
                    break
                count = min(n,ceil(need,q))
                loss += count
                need -= count*q
            assert need<=0
            if loss>daily[t]:
                daily[t],cause[t] = loss,r
        excess = max(daily)+z-old.demand
        delay = sum(daily)-b
        return int(bool(legacy)),int(prior),excess,delay,cause[daily.index(max(daily))]
    return check


def run():
    out = []
    cuts = []
    feasible = {}
    masters = []
    checks = {}
    for batch in ('first','second'):
        source = HERE.parent/'v301_phase7b7e/results'/f'7e-{batch}-summary.csv'
        for record in csv.DictReader(source.open()):
            name,arm = record['panel'],record['method']
            if arm.startswith('D'):
                continue
            path = ROOT.parent/f'v301-7b7e-{batch}'/name/arm/'events.jsonl'
            assert hashlib.sha256(path.read_bytes()).hexdigest()==record['events_sha256']
            if name not in checks:
                _,size,rep,mode,_ = name.split('-')
                data = panel(size,int(rep),mode=='multi')
                checks[name] = data,diagnostic(data),compile_bound(data.inst)
            data,test,(pool,linear) = checks[name]
            final = list(map(num,ast.literal_eval(record['levels'])))
            i = data.inst
            scale = lcm(i.budget.denominator, *(h.denominator for h in i.holding.values()),
                        *(a.pre_cost.denominator for a in i.activities.values() if a.pre_cost is not None))
            m = calls = 0
            for line in path.read_text().splitlines():
                e = json.loads(line).get('event',{})
                kind = e.get('event')
                if kind=='candidate':
                    assert e['root']==data.identity()
                if kind=='request':
                    task = e['task']
                    level = len(task['locks'])+1
                    assert task['locks']==final[:level-1]
                    calls += 1
                if kind=='response':
                    if task['fixed'] is None:
                        m += 1
                        assert e['status']==2
                        value = Fraction(round(num(e['objective'])),scale if level==3 else 1)
                        assert abs(round(num(e['objective']))-num(e['objective']))<1e-6
                        gap = (value-final[level-1])*(1 if level==1 else -1)
                        assert gap>=0,(name,arm,level,value,final)
                        master = [name,arm,m,level,len(task['tracks']),value,final[level-1],gap,'']
                        masters.append(master)
                    else:
                        w, = task['tracks']
                        z,b = task['target']
                        prep = {tuple(k):v for k,v in task['fixed']}
                        x = replay(data.inst,'PRE',prep,{}).terminal
                        a,p,u,v,r = test(w,z,b,x)
                        assert e['status'] in (2,3)
                        bounds = pool(w,x)
                        if e['status']==2:
                            feasible.setdefault((name,w),[]).append((z,b,x))
                            assert bounds[0]>=z and bounds[1]<=b
                            assert not(a or p or u>0 or v>0)
                        else:
                            master[-1]='oracle'
                            row = linear(w,x,z,b)
                            if row:
                                typ,days,rhs,coef = row
                                violation = rhs-sum(n*x.get(s,0) for s,n in coef.items())+(z if typ=='OTD' else -b)
                                assert violation>0
                                cuts.append([name,arm,m,w,typ,days,rhs,violation,
                                             json.dumps([(s,str(n)) for s,n in coef.items()])])
                        out.append([name,arm,m,level,w,z,b,e['status'],a,p,u,v,r,*bounds,
                                    json.dumps(sorted(x.items()))])
                if kind=='cut':
                    master[-1]='cut'
                if kind=='lock':
                    master[-1]='lock'
                    assert master[-2]==0
                    x = replay(i,'PRE',{tuple(k):v for k,v in e['prep']},{}).terminal
                    for w,(z,b) in e['traces'].items():
                        feasible.setdefault((name,w),[]).append((z,b,x))
            assert m==int(record['masters']) and calls==int(record['calls'])
    checked = 0
    for name,arm,m,w,typ,days,rhs,violation,coef in cuts:
        weights = {tuple(s):Fraction(n) for s,n in json.loads(coef)}
        for z,b,x in feasible[name,w]:
            assert sum(n*x.get(s,0) for s,n in weights.items()) >= rhs+(z if typ=='OTD' else -b)
            checked += 1
    print('row vs feasible trace checks',checked)
    for file,header,records in [
        ('cuts','panel arm iteration track type days rhs violation coefficients',cuts),
        ('masters','panel arm iteration level tracks objective final gap outcome',masters),
        ('oracle','panel arm iteration level track z bd status legacy peak excess_otd excess_bd peak_resource max_z min_bd day due ready stock',out)]:
        print(file,len(records),Counter(row[-1] if file=='masters' else row[4] if file=='cuts' else row[7] for row in records))
        with (HERE/(file+'.csv')).open('w',newline='') as f:
            writer = csv.writer(f)
            writer.writerow(header.split())
            writer.writerows(records)


if __name__=='__main__':
    run()



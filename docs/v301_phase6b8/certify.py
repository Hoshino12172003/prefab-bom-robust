"""Single authorized Phase 6B-8 session, 12 joint stages then 8 fixed stages."""
import json
import os
import subprocess
import sys
import time
from audit import D, OLD, tasks, sha

ROOT=D.parents[1]
OUT=D/'run'
PLAN=D/'manifest.json'
BASE='6c872f2077450c6ea0c4d23394f03df7ff0b9025'
PARAMS=dict(Threads=1,TimeLimit=120,Seed=0,MIPGap=0,MIPGapAbs=0,IntFeasTol=1e-9,
            FeasibilityTol=1e-8,SoftMemLimit=1,MemLimit=2,LogToConsole=0)


def write(p,obj):
    with p.open('x',newline='\n') as f:
        json.dump(obj,f,indent=1,sort_keys=True)
        f.flush()
        os.fsync(f.fileno())


def model(m,domain,budget,fixed,tracks):
    def var(name,ub):
        return m.addVar(name=name,vtype='I',ub=ub)
    g,a,b = [var(k,4) for k in 'gab']
    cost = var('cost',8)
    m.addConstr(g+a+b<=4)
    m.addConstr(cost==g+2*a+2*b)
    if fixed is not None:
        for n,q in zip((g,a,b),fixed):
            m.addConstr(n==q)
    else:
        m.addConstr(cost<=budget)
    if domain=='G':
        m.addConstr(a+b==0)
    if domain=='Dedicated':
        m.addConstr(g==0)
    if domain=='Strict':
        m.addConstr(g>=1)
        m.addConstr(a+b>=1)
    z,h=var('OTD',4),var('BD',8)
    for s,cal in enumerate(tracks):
        raw = g
        stock = [a,b]
        debt = [2,2]
        delay = 0
        for t in range(2):
            label = f'{s}{t}'
            make = [var(f'm{label}{i}',cal[t+2]) for i in range(2)]
            m.addConstr(sum(make)<=cal[t])
            left = var('g'+label,4)
            m.addConstr(left==raw-sum(make))
            raw = left
            for i in range(2):
                k=label+str(i)
                deliver = var('d'+k,2)
                end = var('e'+k,4)
                unpaid = var('u'+k,2)
                m.addConstr(end==stock[i]+make[i]-deliver)
                m.addConstr(unpaid==debt[i]-deliver)
                stock[i],debt[i]=end,unpaid
                delay += unpaid
            if t==0:
                m.addConstr(z<=4-sum(debt))
        m.addConstr(h>=delay)
    return [z,h] if fixed is not None else [z,h,cost]


def replay(case,x):
    g,a,b = (x[k] for k in 'gab')
    assert min(x.values())>=0 and g+a+b<=4 and x['cost']==g+2*(a+b)
    assert {'Fixed':[g,a,b]==case['fixed'],'G':a+b==0,'Dedicated':g==0,
            'Strict':g>0 and a+b>0,'Open':True}[case['domain']]
    if case['budget'] is not None:
        assert x['cost']<=case['budget']
    perf=[]
    for j,c in enumerate(case['tracks']):
        made,served=[0,0],[0,0]
        delay=0
        for t in range(2):
            k=f'{j}{t}'
            total=0
            for i,start in enumerate((a,b)):
                r=k+str(i)
                q=x['m'+r]
                assert q<=c[2+t]
                total+=q
                made[i]+=q
                served[i]+=x['d'+r]
                assert start+made[i]==served[i]+x['e'+r]
                assert served[i]+x['u'+r]==2
            assert total<=c[t] and sum(made)+x['g'+k]==g
            if t==0:
                on=sum(served)
            delay+=4-sum(served)
        perf.append([on,delay])
    assert min(q for q,d in perf)>=x['OTD'] and max(d for q,d in perf)<=x['BD']
    return perf


def scope(gp):
    git=lambda *args:subprocess.check_output(['git',*args],text=True).strip()
    assert os.path.samefile(os.getcwd(),ROOT) and git('rev-parse','HEAD')==BASE and not git('diff','HEAD','--name-only')
    assert git('branch','--show-current')=='codex/v301-phase6b8-independent-review'
    cases=json.loads(json.dumps(list(tasks())))
    files=[D/'certify.py',D/'audit.py',D/'protocol.md',OLD/'SHA256SUMS.txt']
    order=[[i,name] for i,c in enumerate(cases) for name in ['OTD','BD','cost'][:len(c['target'])]]
    assert len(order)==20 and len(cases)==8
    return dict(base=BASE,params=PARAMS,cases=cases,order=order,version=list(gp.gurobi.version()),
                hashes={p.relative_to(ROOT).as_posix():sha(p) for p in files},limit=20)


def main(freeze):
    import gurobipy as gp
    import psutil
    data=scope(gp)
    assert not OUT.exists()
    if freeze:
        assert not PLAN.exists()
        plan=dict(scope=data,matrices=[])
    else:
        plan=json.loads(PLAN.read_bytes())
        assert data==plan['scope'] and len(plan['matrices'])==8
        OUT.mkdir()
        write(OUT/'session.json',dict(plan=sha(PLAN),approval='User: up to 20 on the listed witness only',start=time.time()))
    calls=done=0
    try:
        with gp.Env(params=PARAMS) as env:
            for i,c in enumerate(data['cases']):
                with gp.Model(env=env) as m:
                    levels=model(m,c['domain'],c['budget'],c['fixed'],c['tracks'])
                    m.update()
                    assert m.NumVars==m.NumIntVars
                    identity=[m.Fingerprint,m.NumVars,m.NumConstrs,m.NumNZs]
                    if freeze:
                        plan['matrices'].append(identity)
                        continue
                    assert identity==plan['matrices'][i]
                    locks={}
                    parent=None
                    for j,v in enumerate(levels):
                        m.setObjective(v,-1 if j==0 else 1)
                        m.update()
                        name=v.VarName
                        assert calls<20 and data['order'][calls]==[i,name]
                        assert psutil.virtual_memory().available>4*2**30
                        stem=OUT/f'{calls+1:02}'
                        log=stem.with_suffix('.log')
                        slot=stem.with_suffix('.slot')
                        result=stem.with_suffix('.json')
                        m.Params.LogFile=log.relative_to(ROOT).as_posix()
                        write(slot,dict(plan=sha(PLAN),case=i,level=name,parent=parent,locks=locks,matrix=m.Fingerprint))
                        calls+=1
                        m.optimize()
                        m.Params.LogFile=''
                        raw={v.VarName:v.X for v in m.getVars()} if m.SolCount else {}
                        write(result,dict(slot=sha(slot),log=sha(log),status=m.Status,seconds=m.Runtime,peakGB=m.MaxMemUsed,
                            solution=dict(x=raw,value=m.ObjVal,bound=m.ObjBound,unrounded=m.ObjBoundC,
                                          gap=m.MIPGap,residual=[m.IntVio,m.ConstrVio,m.BoundVio]) if raw else None))
                        assert m.Status==2 and raw and m.MIPGap==0 and 'Optimal solution found' in log.read_text(errors='replace')
                        assert m.IntVio<=1e-9 and max(m.ConstrVio,m.BoundVio)<=1e-8
                        x={k:round(y) for k,y in raw.items()}
                        assert len(x)==m.NumVars and all(abs(raw[k]-n)<=1e-9 for k,n in x.items())
                        assert all(u.LB<=x[u.VarName]<=u.UB for u in m.getVars())
                        for row in m.getConstrs():
                            expr=m.getRow(row)
                            assert row.RHS.is_integer() and all(expr.getCoeff(t).is_integer() for t in range(expr.size()))
                            lhs=sum(int(expr.getCoeff(t))*x[expr.getVar(t).VarName] for t in range(expr.size()))
                            assert {'=':lhs==row.RHS,'<':lhs<=row.RHS,'>':lhs>=row.RHS}[row.Sense]
                        val=x[name]
                        assert max(abs(y-val) for y in [m.ObjVal,m.ObjBound,m.ObjBoundC])<=1e-7
                        assert all(x[k]==y for k,y in locks.items()) and val==c['target'][j]
                        perf=replay(c,x)
                        assert min(q for q,d in perf)==x['OTD']
                        if j:
                            assert max(d for q,d in perf)==x['BD']
                        if j==len(levels)-1:
                            assert [x[k] for k in 'gab'] in c['allowed']
                        else:
                            m.addConstr(v==val)
                        locks[name]=val
                        parent=sha(result)
                        done+=1
                        print(done,i,name,val,flush=True)
        if freeze:
            write(PLAN,plan)
        else:
            assert calls==done==20
    finally:
        if not freeze:
            write(OUT/'closed.json',dict(calls=len(list(OUT.glob('*.slot'))),certified=done,
                                         execution_authorized=False,end=time.time()))


if __name__=='__main__':
    if sys.argv[1:] not in (['freeze'],['execute']):
        raise SystemExit('freeze or execute')
    main(sys.argv[1]=='freeze')

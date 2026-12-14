"""One-shot two-gate pilot, no retries."""
import json
import os
import time
import hashlib
from pathlib import Path
import psutil
from .limited import (gp, tiny, enumerate_tiny, automotive, lift, POLICIES, RADIX, require)
from prefab_v301_v2.model import ROOT,periodic

DOC=ROOT/'docs/v301_phase6b2'
OUT=DOC/'run'
PARAMS=dict(TimeLimit=120,Threads=1,Seed=0,MIPGap=0,MIPGapAbs=0,IntFeasTol=1e-9,
            FeasibilityTol=1e-8,SoftMemLimit=1,MemLimit=2,LogToConsole=0)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(name,body):
    with (OUT/name).open('x') as f:
        json.dump(body,f,sort_keys=True)
        f.flush()
        os.fsync(f.fileno())


def verify(m,v,prev,parts,is_auto):
    z,bd,scale,digits,prices,B=parts
    require(m.Status==2 and m.SolCount and m.MIPGap==0,'optimal')
    require(m.IntVio<=1e-9 and m.ConstrVio<=1e-8 and m.BoundVio<=1e-8,'quality')
    raw=m.getAttr('X',m.getVars())
    vals=list(map(round,raw))
    x={a.VarName:n for a,n in zip(m.getVars(),vals)}
    require(len(x)==len(vals) and all(a.LB<=n<=a.UB and a.VType=='I'
            for a,n in zip(m.getVars(),vals)),'domain')
    for row in m.getConstrs():
        e=m.getRow(row)
        diff=sum(int(e.getCoeff(j))*vals[e.getVar(j).index] for j in range(e.size()))-int(row.RHS)
        require({'=':diff==0,'<':diff<=0,'>':diff>=0}[row.Sense],row.ConstrName)
    val=x[v.VarName]
    require(max(abs(n-val) for n in (m.ObjVal,m.ObjBound,m.ObjBoundC))<=1e-7,'bound')
    require(all(x[k]==y for k,y in prev.items()),'lock')
    spend=prices[0]*x['packs'] if is_auto else sum(p*x[f'option{j}'] for j,p in enumerate(prices))
    slack=0
    for a in digits:
        slack=slack*RADIX+x[a.VarName]
    require(slack==(B-spend)*scale,'spend')
    if not is_auto:
        service,delay,cost=enumerate_tiny(prices,B)
        target=int((B-cost)*scale)
        expect=[service,delay]+[target//RADIX**j%RADIX for j in reversed(range(len(digits)))]
        require(val==expect[len(prev)],'independent oracle')
    return dict(value=val,objective=m.ObjVal,bound=m.ObjBound,continuous_bound=m.ObjBoundC,
                gap=m.MIPGap,seconds=m.Runtime,peakGB=m.MaxMemUsed,raw=raw,x=x,status=m.Status,
                residual=[m.IntVio,m.ConstrVio,m.BoundVio],cost=str(spend))


def run():
    plan=json.loads((DOC/'plan.json').read_text())
    require(all(sha(ROOT/f)==s for f,s in plan['files'].items()),'freeze')
    require(not OUT.exists() and Path.cwd()==ROOT and plan['params']==PARAMS,'session')
    OUT.mkdir()
    save('start.json',dict(plan=sha(DOC/'plan.json'),version=gp.gurobi.version(),time=time.time()))
    count=0
    complete=0
    try:
        with gp.Env(params=PARAMS) as env:
            for j in range(9):
                if j==5:
                    require(count==36 and complete==5,'gate')
                    save('gate.json',dict(accepted=5,count=count))
                    _,b,_,normal,_,_=periodic.build()
                big=j>=5
                with gp.Model(env=env) as m:
                    if big:
                        parts,data=automotive(m,b,j-5)
                        name=POLICIES[j-5]
                        identity=data.identity()
                    else:
                        parts=tiny(m,j)
                        name='tiny'+str(j)
                        identity=sha(DOC/'plan.json')
                    z,bd,scale,digits,prices,B=parts
                    require(len(digits)==plan['digits'][j],'level count')
                    locks={}
                    parent=None
                    for v in [z,bd,*digits]:
                        m.setObjective(v,1 if v is bd else -1)
                        m.update()
                        key=v.VarName
                        count+=1
                        require(count<=(58 if big else 36) and psutil.virtual_memory().available>4*2**30,'cap')
                        prefix=f'{count:02}'
                        log=(OUT/(prefix+'.log')).relative_to(ROOT)
                        m.Params.LogFile=log.as_posix()
                        save(prefix+'.slot',dict(id=name,identity=identity,index=count,level=key,
                             locks=locks,matrix=m.Fingerprint,scale=scale,budget=str(B),parent=parent))
                        m.optimize()
                        m.Params.LogFile=''
                        require('Optimal solution found' in log.read_text(errors='replace'),'log')
                        r=verify(m,v,locks,parts,big)
                        save(prefix+'.json',dict(**r,log=sha(log),slot=sha(OUT/(prefix+'.slot'))))
                        print(count,name,key,r['value'],r['seconds'],flush=True)
                        parent=sha(OUT/(prefix+'.json'))
                        locks[key]=r['value']
                        if v is not digits[-1]:
                            m.addConstr(v==r['value'])
                    if big:
                        a=lift(data.inst,j-5,r['x'],normal)
                        require(a['cost']==r['cost'] and min(s[0] for s in a['scores'].values())==locks['z']
                                and max(s[1] for s in a['scores'].values())==locks['bd'],'physical replay')
                    else:
                        a=dict(expected=list(map(str,enumerate_tiny(prices,B))))
                    save(name+'.json',dict(**a,parent=parent,locks=locks,spend=r['cost']))
                    complete+=1
    except BaseException as e:
        save('failure.json',dict(error=repr(e)))
        raise
    finally:
        save('closed.json',dict(charged=len(list(OUT.glob('*.slot'))),completed=complete,
                                execution_authorized=False,time=time.time(),
                                peak_MiB=psutil.Process().memory_info().peak_wset/2**20))


if __name__=='__main__':
    run()

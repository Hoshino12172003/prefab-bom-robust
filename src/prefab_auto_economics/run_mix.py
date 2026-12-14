"""Single session, only Open and Strict at the preregistered low budget."""
from pathlib import Path
import csv
import json
import os
import time
import psutil
from .mix import build,lift,require
from .identify import D,S,ROOT
from .limited import RADIX
from .pilot import PARAMS,sha,periodic,gp
from fractions import Fraction as F

RUN=D/'run'


def save(key,body):
    with (RUN/key).open('x') as f:
        json.dump(body,f,sort_keys=True)
        f.flush()
        os.fsync(f.fileno())


def verify(m,v,prev,parts):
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
    spend=sum(p*x[k] for k,p in zip('RIF',prices))
    slack=0
    for a in digits:
        slack=slack*RADIX+x[a.VarName]
    require(slack==(B-spend)*scale,'spend')
    return dict(value=val,objective=m.ObjVal,bound=m.ObjBound,continuous_bound=m.ObjBoundC,
                gap=m.MIPGap,seconds=m.Runtime,peakGB=m.MaxMemUsed,raw=raw,x=x,status=m.Status,
                residual=[m.IntVio,m.ConstrVio,m.BoundVio],cost=str(spend))


def main():
    require(Path.cwd()==ROOT and not RUN.exists(),'session')
    with (D/'domains.csv').open() as f:
        expected={a['domain']:a for a in csv.DictReader(f) if a['panel']=='ALL' and a['budget_id']=='low'}
    _,b,_,normal,_,_=periodic.build()
    RUN.mkdir()
    files=[D/'plan.md',D/'domains.csv',D/'vectors.csv',*Path('src/prefab_auto_economics').glob('*.py')]
    save('scope.json',dict(params=PARAMS,cap=14,files={str(p.relative_to(ROOT)):sha(p) for p in
                         (q.resolve() for q in files)},start=time.time()))
    calls=done=0
    try:
        with gp.Env(params=PARAMS) as env:
            for name in ('Open','Strict'):
                with gp.Model(env=env) as m:
                    parts,data=build(m,b,name)
                    z,bd,scale,digits,prices,budget=parts
                    require(scale==S and len(digits)<=5,'scale')
                    parent=None
                    locks={}
                    ref=expected[name]
                    for v in [z,bd,*digits]:
                        m.setObjective(v,1 if v is bd else -1)
                        m.update()
                        calls+=1
                        key=f'{calls:02}'
                        log=(RUN/(key+'.log')).relative_to(ROOT)
                        require(calls<=14 and psutil.virtual_memory().available>4*2**30,'limits')
                        m.Params.LogFile=log.as_posix()
                        save(key+'.slot',dict(name=name,level=v.VarName,locks=locks,parent=parent,
                             matrix=m.Fingerprint,identity=data.identity(),scale=S))
                        m.optimize()
                        m.Params.LogFile=''
                        require('Optimal solution found' in log.read_text(errors='replace'),'log')
                        # Use 6B-2 integer replay with the three PRE quantities as cost drivers.
                        r=verify(m,v,locks,parts)
                        save(key+'.json',dict(**r,log=sha(log),slot=sha(RUN/(key+'.slot'))))
                        parent=sha(RUN/(key+'.json'))
                        val=r['value']
                        locks[v.VarName]=val
                        target=[int(ref['OTD']),int(ref['BD'])]+[int((budget-F(ref['spend']))*S)//1000**j%1000
                                                                   for j in reversed(range(len(digits)))]
                        require(target[len(locks)-1]==val,'enum mismatch')
                        print(name,v.VarName,val,flush=True)
                        if v is not digits[-1]:
                            m.addConstr(v==val)
                    x=r['x']
                    require([x[k] for k in 'RIF']==[int(ref[k]) for k in 'RIF'] and ref['L3_count']=='1','composition')
                    a=lift(data.inst,x,normal)
                    require(a['cost']==r['cost'] and min(s[0] for s in a['scores'].values())==locks['z']
                            and max(s[1] for s in a['scores'].values())==locks['bd'],'flow')
                    save(name+'.json',dict(**a,parent=parent,locks=locks))
                    done+=1
    except BaseException as exc:
        save('failure.json',dict(error=repr(exc)))
        raise
    finally:
        save('closed.json',dict(execution_authorized=False,calls=len(list(RUN.glob('*.slot'))),done=done,
                                end=time.time(),peakMiB=psutil.Process().memory_info().peak_wset/2**20))


if __name__=='__main__':
    main()

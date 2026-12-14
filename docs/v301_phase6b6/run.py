"""One session only. Freeze matrices without solving first."""
import json
import os
import subprocess
import sys
import time
import psutil
from fractions import Fraction
from models import CASES, SP, automotive, technical, B, S, C
from reference import D, expected, check_technical, SCALE, CAP
from prefab_auto_economics.pilot import gp, PARAMS, sha
from prefab_auto_economics.mix import lift

RUN = D/'run'
PLAN = D/'manifest.json'
BASE = '69077ff84b7664916c1d0c859abc332455a0217b'


def put(path, data):
    with path.open('x',encoding='utf8') as out:
        json.dump(data,out,sort_keys=True,indent=1)
        out.flush()
        os.fsync(out.fileno())


def scope():
    git = lambda *cmd: subprocess.check_output(['git',*cmd],text=True).strip()
    assert git('rev-parse','HEAD')==BASE and not git('diff','HEAD','--name-only')
    assert git('branch','--show-current')=='codex/v301-phase6b6-certification'
    files = [*D.glob('*.py'),D/'protocol.md',D.parent/'v301_phase6b5/protocol.md',
             D.parent/'v301_phase6b3/vectors.csv',D.parent/'v301_phase6b5/calendar.csv']
    assert S==SCALE and B*S==CAP
    return dict(base=BASE,params=PARAMS,version=list(gp.gurobi.version()),cap=46,
                files={str(p.as_posix()):sha(p) for p in files},prices=list(map(str,C)),
                panel=list(SP),budget=str(B),cases=[list(c) for c in CASES],
                order=[list(c)+[level] for c in CASES for level in
                       {'SP':['z','bd','s3','s2','s1','s0'],'E6':['z','bd'],'E5':['z','bd','cost']}[c[0]]])


def check(m,locks,obj):
    assert m.Status==2 and m.SolCount and m.MIPGap==0
    assert m.IntVio<=1e-9 and max(m.ConstrVio,m.BoundVio)<=1e-8
    vals = m.getVars()
    n = [round(a.X) for a in vals]
    x = {a.VarName:q for a,q in zip(vals,n)}
    assert len(x)==len(n) and all(a.LB<=q<=a.UB and a.VType=='I' and abs(q-a.X)<=1e-9 for a,q in zip(vals,n))
    for row in m.getConstrs():
        e = m.getRow(row)
        assert row.RHS.is_integer()
        lhs = 0
        for j in range(e.size()):
            assert e.getCoeff(j).is_integer()
            lhs += int(e.getCoeff(j))*n[e.getVar(j).index]
        assert {'=':lhs==row.RHS,'<':lhs<=row.RHS,'>':lhs>=row.RHS}[row.Sense]
    assert all(x[k]==v for k,v in locks.items())
    assert max(abs(v-x[obj]) for v in (m.ObjVal,m.ObjBound,m.ObjBoundC))<=1e-7
    return x


def session(freeze):
    meta = scope()
    assert len(meta['order'])==46 and not RUN.exists()
    if freeze:
        assert not PLAN.exists()
        plan = dict(scope=meta,matrices=[],reference=[],execution_authorized=False)
    else:
        plan = json.loads(PLAN.read_text())
        assert plan['scope']==meta and len(plan['matrices'])==17
        RUN.mkdir()
        put(RUN/'session.json',dict(manifest=sha(PLAN),approval='User approved E6 16 + E5 24 + SP Open 6 only; no retries',start=time.time()))
    done = calls = 0
    try:
        with gp.Env(params=PARAMS) as env:
            for idx,case in enumerate(CASES):
                ans = expected(case)
                with gp.Model(env=env) as m:
                    if case[0]=='SP':
                        objectives,i,normal = automotive(m)
                    else:
                        objectives = technical(m,case)
                    m.update()
                    signature = [m.Fingerprint,m.NumVars,m.NumConstrs,m.NumNZs]
                    assert m.NumIntVars==m.NumVars and len(objectives)==len(ans)
                    if freeze:
                        plan['matrices'].append(signature)
                        plan['reference'].append(ans)
                        continue
                    assert signature==plan['matrices'][idx] and ans==plan['reference'][idx]
                    locks = {}
                    parent = None
                    for j,v in enumerate(objectives):
                        key = v.VarName
                        m.setObjective(v,1 if key in ('bd','cost') else -1)
                        m.update()
                        assert calls<46 and meta['order'][calls]==[*case,key]
                        assert psutil.virtual_memory().available>4*2**30
                        stem = RUN/f'{calls+1:02}'
                        log = stem.with_suffix('.log')
                        slot = stem.with_suffix('.slot')
                        dest = stem.with_suffix('.json')
                        m.Params.LogFile = log.as_posix()
                        put(slot,dict(case=case,level=key,locks=locks,parent=parent,model=m.Fingerprint,manifest=sha(PLAN)))
                        calls += 1
                        m.optimize()
                        m.Params.LogFile = ''
                        put(dest,dict(slot=sha(slot),log=sha(log),status=m.Status,seconds=m.Runtime,peakGB=m.MaxMemUsed,
                                      result=dict(x={a.VarName:a.X for a in m.getVars()},objective=m.ObjVal,bound=m.ObjBound,
                                                  unrounded=m.ObjBoundC,gap=m.MIPGap,residual=[m.IntVio,m.ConstrVio,m.BoundVio])
                                      if m.SolCount else None))
                        assert 'Optimal solution found' in log.read_text(errors='replace')
                        x = check(m,locks,key)
                        assert x[key]==ans[j]
                        if case[0]=='SP':
                            restored = lift(i,x,normal)
                            costs = sum(x[k]*c for k,c in zip('RIF',C))
                            assert costs==Fraction(restored['cost'])<=B
                            assert (B-costs)*S==sum(x[f's{h}']*1000**h for h in range(4))
                            scores = list(restored['scores'].values())
                            assert min(a[0] for a in scores)==x['z']
                            assert max(a[1] for a in scores)<=x['bd']
                            if j:
                                assert max(a[1] for a in scores)==x['bd']
                                assert [x[k] for k in 'RIF']==[7,30,0]
                            put(stem.with_suffix('.lift'),restored)
                        else:
                            check_technical(case,x)
                        parent = sha(dest)
                        locks[key] = x[key]
                        if j+1<len(ans):
                            m.addConstr(v==x[key])
                        done += 1
                        print(done,case,key,x[key],flush=True)
        if freeze:
            put(PLAN,plan)
        else:
            assert done==calls==46
    finally:
        if not freeze:
            put(RUN/'closed.json',dict(calls=len(list(RUN.glob('*.slot'))),certified=done,
                end=time.time(),execution_authorized=False))


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['freeze'],['execute']):
        raise SystemExit('require freeze or execute and assertions')
    session(sys.argv[1]=='freeze')

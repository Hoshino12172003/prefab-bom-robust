"""Small technical validation only. No solver dispatch."""
from dataclasses import replace
from pathlib import Path
from hashlib import sha256
import json
import os
from gurobipy import GRB
from prefab_v301.direct_check import witness, exact
from .model import require, mixed, replay, semantic_hash, V2


def fixed_model(data, env, starts, scenario):
    i=data.inst
    single=replace(i,scenarios={scenario:i.scenarios[scenario]})
    return V2(replace(data,inst=single),env,fixed=dict(starts))


def recover(d, values):
    """Integer reconstruction and independent action ledger, including fixed bounds."""
    m=d.model
    require(len(values)==m.NumVars==len(d.v),'size')
    x={}
    for j,((k,v),n) in enumerate(zip(d.v.items(),values)):
        require(v.index==j and v.VType=='I' and abs(n-round(n))<=1e-8
                and v.LB<=round(n)<=v.UB,'integer bounds')
        x[k]=round(n)
    vector=list(x.values())
    for row in m.getConstrs():
        e=m.getRow(row)
        diff=sum(exact(e.getCoeff(j))*vector[e.getVar(j).index] for j in range(e.size()))-exact(row.RHS)
        require({'=':diff==0,'>':diff>=0,'<':diff<=0}[row.Sense],'row residual')
    def actions(kind,w):
        return {k[2:]:n for k,n in x.items() if n and k[:2]==(kind,w)}
    i=d.data.inst
    prep=actions('x','PRE')
    if d.fixed is not None:
        require(prep=={k:n for k,n in d.fixed.items() if n},'policy drift')
    if i.terminal.id=='Strict Mixed':
        require(mixed(replay(i,'PRE',prep,{}).terminal),'mix')
    reconstructed,obj,traces=witness(d.data,prep,{w:(actions('x',w),actions('y',w)) for w in i.scenarios})
    require(all(x.get(k,0)==n for k,n in reconstructed.items() if k[0] not in ('b','z')),'state replay')
    l=len(d.locks)
    require(obj[:l]==d.locks and x['z',]==obj[0] and (not l or x['b',]==obj[1]),'lock')
    ticks=obj[l]*(d.scale if l==2 else 1)
    require(m.ModelSense==(-1 if l==0 else 1) and m.ObjCon==0 and
            sum(exact(v.Obj)*x[k] for k,v in d.v.items())==ticks,'objective')
    return dict(value=str(obj[l]),ticks=int(ticks),prep=sorted(prep.items()),
                scenarios={w:[t.on_time,t.backlog_vehicle_days] for w,t in traces.items()},
                solution=vector)


def certify(d, item, previous=None):
    """Only read a completed real model. No certificate from a supplied vector."""
    m=d.model
    level=len(d.locks)
    require(d.data.identity()==item['input'] and d.fixed is None,'joint input')
    if level:
        require(previous['sha']==semantic_hash(previous['record']) and
                previous['record']['model']==d.identity and
                tuple(previous['record']['locks'])+(previous['record']['ticks'],)==d.locks,'chain')
    rec=dict(model=d.identity,task=[item['id'],f'L{level+1}'],input=d.data.identity(),locks=d.locks,parent=previous['sha'] if previous else None,
             matrix=m.Fingerprint,status=m.Status)
    if item['target']=='INFEASIBLE':
        require(m.Status==GRB.INFEASIBLE and not level and not m.SolCount,'infeasible proof')
    else:
        rec.update(optimal(d))
        require(rec['value']==item['target'][level],'technical mismatch')
        if level<2:
            d._advance(rec['ticks'])
    return dict(record=rec,sha=semantic_hash(rec))


def optimal(d):
    m=d.model
    require(m.Status==GRB.OPTIMAL and m.SolCount and m.MIPGap==0,'no closed optimum')
    r=recover(d,m.getAttr('X',m.getVars()))
    require(max(abs(a-r['ticks']) for a in (m.ObjVal,m.ObjBound,m.ObjBoundC))<=1e-7,'bound')
    return dict(**r,objective=m.ObjVal,bound=m.ObjBound,raw_bound=m.ObjBoundC,gap=m.MIPGap)


def certify_fixed(d,parent,scenario,original):
    p=parent['record']
    require(parent['sha']==semantic_hash(p) and len(p['locks'])==2 and
            list(d.data.inst.scenarios)==[scenario] and not d.locks and
            sorted((k,v) for k,v in d.fixed.items() if v)==[(tuple(k),v) for k,v in p['prep']],'fixed parent')
    expected=replace(original,inst=replace(original.inst,scenarios={scenario:original.inst.scenarios[scenario]}))
    require(original.identity()==p['input'] and d.data.identity()==expected.identity(),'wrong input')
    rec=dict(**optimal(d),task=[p['task'][0],scenario],model=d.identity,parent=parent['sha'],scenario=scenario,matrix=d.model.Fingerprint)
    return dict(record=rec,sha=semantic_hash(rec))


def persist(path,data):
    with Path(path).open('x',encoding='utf8') as f:
        json.dump(data,f,sort_keys=True)
        f.flush()
        os.fsync(f.fileno())


def reserve(folder,protocol,digest,task):
    """Single approved ledger directory. Unfinished, corrupt or failed slots halt progression."""
    raw=Path(protocol).read_bytes()
    spec=json.loads(raw)
    require(sha256(raw).hexdigest()==digest and spec['execution_authorized'] is True,'not authorized')
    order=[(a['id'],step) for a in spec['items']
           for step in [*(f'L{n+1}' for n in range(a['stages'])),*a['fixed']]]
    require(len(order)==len(set(order))==spec['max_calls']==45 and task in order,'scope')
    prior=None
    joint=None
    for j,t in enumerate(order,1):
        path=Path(folder)/str(j)
        if t[1]=='L1':
            joint=None
        token=dict(task=list(t),protocol=digest,index=j,previous=prior,parent=joint)
        if t==task:
            persist(path,token)
            return path
        record=json.loads(path.with_suffix('.ok').read_text())
        require(json.loads(path.read_text())==token and record['token']==token and record['record']['task']==list(t) and
                record['sha']==semantic_hash(record['record']) and record['record']['parent']==joint,'invalid predecessor')
        prior=record['sha']
        if t[1] in ('L1','L2','L3'):
            joint=prior


def finish(path,certificate):
    require(certificate['sha']==semantic_hash(certificate['record']) and
            certificate['record']['task']==json.loads(path.read_text())['task'],'invalid result')
    token=json.loads(path.read_text())
    require(token['parent']==certificate['record']['parent'],'wrong parent')
    persist(path.with_suffix('.ok'),dict(token=token,**certificate))

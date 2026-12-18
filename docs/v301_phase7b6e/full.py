"""U14 only. No optimization when executed directly."""
from pathlib import Path
import sys
from hashlib import sha256
from time import perf_counter
import numpy as np
import psutil
import gurobipy as gp

ROOT = Path(__file__).resolve().parents[2]
for rel in ('src','docs/v301_phase7b5b3','docs/v301_phase7b5b7','docs/v301_phase7b5b8',
            'docs/v301_phase7b5b9','docs/v301_phase7b6'):
    sys.path.insert(0,str(ROOT/rel))
from audit import source, validate, panel, require
from history_screen import FROZEN, inputs
from prefab_v301_casea.model import Compact
from prefab_v301 import lccg
from arms import adaptive
import local

def full():
    require(Path.cwd()==ROOT and __debug__, 'run from repository root without -O')
    i = inputs('Full')
    validate(i,13,source())
    data = panel('Full')
    require(data.identity()==FROZEN['Full']['identity'] and
            lccg.representatives(i)==FROZEN['Full']['mapping'] and
            sum(o.quantity for o in i.orders.values())==28000 and len(i.orders)==1286,'U14')
    return data

def build(data,q,env):
    # Same request semantics as lccg.build with the audited Case A compact rows.
    d = Compact(q.subset(data),env)
    try:
        if q.fixed is None:
            for value in q.locks:
                d._advance(value)
            for j,c in enumerate(q.cuts):
                require(sum(abs(v) for v in [c.rhs,c.z,c.b,*(a for _,a in c.stock)])<2**53,'cut')
                lhs = c.z*d.z+c.b*d.b+gp.quicksum(a*d.v['I','PRE',0,s] for s,a in c.stock)
                d._row(('joint_cut',j),lhs>=c.rhs)
        else:
            require(len(q.tracks)==1 and not q.cuts,'oracle')
            fixed = dict(q.fixed)
            for key,v in d.v.items():
                if key[:2]==('x','PRE'):
                    d._row(('fixed',*key[2:]),v==fixed.pop(key[2:],0))
            require(not fixed,'unknown PRE')
            z,b = q.target
            d._row(('target_service',),d.z>=z)
            d._row(('target_delay',),d.b<=b)
        d.model.update()
        return d
    except BaseException:
        d.model.dispose()
        raise

def integers(a):
    a = np.asarray(a)
    require(np.all(np.abs(a)<2**53) and np.all(a==np.trunc(a)),'unsafe coefficient')
    return a.astype(np.int64)

def snapshot(d):
    # Use exact Python integers when streaming the rows to direct_check.residuals.
    m = d.model
    require(m.NumVars==m.NumIntVars==len(d.v) and m.NumConstrs==len(d.rows)
            and all(v.index==j for j,v in enumerate(d.v.values()))
            and all(r.index==j for j,r in enumerate(d.rows.values()))
            and m.ModelSense==(-1 if not d.locks else 1) and not m.ObjCon
            and all(t=='I' for t in m.getAttr('VType')) and not any(m.getAttr('LB')),'domain')
    a = m.getA().tocsr()
    a.sort_indices()
    coef = integers(a.data)
    ub,obj,rhs = [integers(m.getAttr(k)) for k in ('UB','Obj','RHS')]
    sense = np.asarray(m.getAttr('Sense'),dtype='S1')
    require(np.all(ub>=0) and np.all(np.bincount(a.indices,minlength=len(ub))>0),'bounds/orphan')
    h = sha256(str((d.identity,m.ModelSense,m.NumVars,m.NumConstrs,m.NumNZs)).encode())
    for arr in (ub,obj,rhs,sense,a.indptr,a.indices,coef):
        h.update(arr)
    def rows():
        for j,k in enumerate(d.rows):
            lo,hi = a.indptr[j:j+2]
            yield k,sense[j].decode(),int(rhs[j]),zip(map(int,a.indices[lo:hi]),map(int,coef[lo:hi]))
    cols = [(k,int(u),int(c)) for k,u,c in zip(d.v,ub,obj,strict=True)]
    return cols,rows(),None,h.hexdigest()

def first(data,method):
    if method=='BOM':
        return next(adaptive(data,lambda e: None))
    tracks = tuple(data.inst.scenarios)
    if method=='D3':
        tracks = tuple(dict.fromkeys(lccg.representatives(data.inst).values()))
    return lccg.Request(tracks,(),())

if __name__=='__main__':
    require(psutil.virtual_memory().available>10*local.GIB,'memory')
    data = full()
    print('U14',data.identity(),flush=True)
    with gp.Env(empty=True) as env:
        env.setParam('OutputFlag',0)
        env.setParam('MemLimit',2)
        env.start()
        for method in ('BOM','D3','D'):
            start = perf_counter()
            q = first(data,method)
            d = build(data,q,env)
            m = d.model
            digest = snapshot(d)[3]
            require(m.Status==gp.GRB.LOADED,'not loaded')
            print(method,q.tracks,m.NumVars,m.NumConstrs,m.NumNZs,round(perf_counter()-start,2),
                  round(psutil.Process().memory_info().peak_wset/2**20),digest,flush=True)
            m.dispose()
            del d,m

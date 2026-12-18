"""Non-dispatching model pool for the historical START formulation."""
import json
from hashlib import sha256
from math import isfinite

from prefab_v301.adapter import require
from prefab_v301.direct_input import START
from prefab_v301.direct_milp import gp
from prefab_v301.lccg import build


def integer(v):
    require(isfinite(v) and v == int(v) and abs(v)<2**53, 'unsafe integer')
    return int(v)


def snapshot(d):
    """Batch reads, same digest, index and residual contract as direct_check.matrix."""
    m = d.model
    m.update()
    vs,rs = m.getVars(),m.getConstrs()
    require(len(vs)==len(d.v) and len(rs)==len(d.rows)
            and all(v.sameAs(u) for v,u in zip(vs,d.v.values()))
            and all(v.sameAs(u) for v,u in zip(rs,d.rows.values())), 'index drift')
    require(m.ModelSense==(-1 if not d.locks else 1) and m.ObjCon==0, 'objective')
    require(all(t=='I' for t in m.getAttr('VType')) and not any(m.getAttr('LB')), 'domain')
    cols = [(k,integer(u),integer(c)) for k,u,c in zip(d.v,m.getAttr('UB'),m.getAttr('Obj'),strict=True)]
    require(all(u>=0 for _,u,_ in cols), 'upper bound')
    a = m.getA().tocsr()
    a.sort_indices()
    idx = a.indices.tolist()
    require(len(set(idx))==len(cols), 'orphan')
    ptr = a.indptr.tolist()
    vals = [integer(v) for v in a.data.tolist()]
    rows,seen,dup = [],set(),[]
    for j,(k,s,r) in enumerate(zip(d.rows,m.getAttr('Sense'),m.getAttr('RHS'),strict=True)):
        lo,hi = ptr[j:j+2]
        item = (s,integer(r),tuple(zip(idx[lo:hi],vals[lo:hi])))
        if item in seen:
            dup.append(k)
        seen.add(item)
        rows.append((k,*item))
    h = sha256(json.dumps([m.ModelSense,cols,rows],separators=(',',':')).encode()).hexdigest()
    return cols,rows,dup,h


def symbolic(snap):
    cols,rows,_,_ = snap
    return ({k:(u,c) for k,u,c in cols},
            {k:(s,r,{cols[j][0]:v for j,v in terms}) for k,s,r,terms in rows})


class Pool:
    def __init__(self,data,env):
        require(data.clock==START and not data.lifetime, 'START only')
        self.data,self.env,self.root = data,env,data.identity()
        self.master = self.oracle = self.last = None

    def close(self):
        for d in (self.master,self.oracle):
            if d is not None:
                d.model.dispose()
        self.master = self.oracle = self.last = None

    def get(self,q):
        require(self.root==self.data.identity(), 'input drift')
        if q.fixed is not None:
            require(len(q.tracks)==1 and not q.cuts, 'single oracle')
            if self.oracle is None:
                self.oracle = build(self.data,q,self.env)
            else:
                self.refresh(q)
            return self.oracle
        if self.master is None:
            self.master = build(self.data,q,self.env)
        else:
            self.extend(q)
        self.last = q
        return self.master

    def refresh(self,q):
        d = self.oracle
        old, = d.data.inst.scenarios
        w, = q.tracks
        d.data = q.subset(self.data)
        d.identity = d.data.identity()
        caps = d.data.inst.scenarios[w].post_caps
        def rename(table):
            return {(k[0],w,*k[2:]) if len(k)>1 and k[1]==old else k:v for k,v in table.items()}
        d.v,d.rows = rename(d.v),rename(d.rows)
        fixed = dict(q.fixed)
        for k,c in d.rows.items():
            if k[:2]==('day',w):
                c.RHS = caps[k[3]][k[2]]
            elif k[0]=='fixed':
                c.RHS = fixed.pop(k[1:],0)
        require(not fixed,'foreign PRE')
        d.rows['target_service',].RHS,d.rows['target_delay',].RHS = q.target
        for k,v in d.v.items():
            if k[:2]==('x',w):
                a = d.data.inst.activities[k[3]]
                v.UB = min(caps[r][k[2]]//n for r,n in a.uses)
        d.model.update()

    def extend(self,q):
        d,p = self.master,self.last
        require(q.tracks[:len(p.tracks)]==p.tracks and q.cuts[:len(p.cuts)]==p.cuts
                and q.locks[:len(p.locks)]==p.locks,'non-monotone master')
        d.data = q.subset(self.data)
        d.identity = d.data.identity()
        for w in q.tracks[len(p.tracks):]:
            d._block(w)
            d._row(('floor',w),d.z<=d.otd[w])
            d._row(('ceiling',w),d.b>=d.bd[w])
        for j in range(len(p.cuts),len(q.cuts)):
            c = q.cuts[j]
            require(sum(abs(v) for v in [c.rhs,c.z,c.b,*(a for _,a in c.stock)])<2**53,'unsafe cut')
            lhs = c.z*d.z+c.b*d.b+gp.quicksum(a*d.v['I','PRE',0,s] for s,a in c.stock)
            d._row(('joint_cut',j),lhs>=c.rhs)
        for val in q.locks[len(p.locks):]:
            d._advance(val)
        d.model.update()

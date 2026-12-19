"""Frozen candidate. Yields loaded models only; no solver dispatch."""
from dataclasses import replace
from itertools import accumulate
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for name in ('src','docs/v301_phase7b5b9','docs/v301_phase7b6','docs/v301_phase7b6e'):
    sys.path.insert(0,str(ROOT/name))
from arms import adaptive
from pool import snapshot
from prefab_v301 import lccg
from prefab_v301.adapter import require
from prefab_v301.bom_cuts import Cut,Resources,ceil
from prefab_v301.direct_input import START
from prefab_v301.direct_preflight import semantic_hash,normalized
from prefab_v301.multipeak import separate
from prefab_v301.verification import joint_objectives,replay

ARMS = ('D','G','B','DJ','DM','BJ','BM','BS')


def anchor(L,K):
    # Recover a fixed affine branch of the 7A pointwise maximum.
    H = len(L)
    left = list(accumulate(range(H),lambda a,b:a if L[a]>=L[b] else b))
    right = list(accumulate(reversed(range(H)),lambda a,b:a if L[a]>=L[b] else b))[::-1]
    weights = [0]*H
    m = 0
    for t,(s,a) in enumerate(zip(left,right)):
        if L[s]+L[a]-K>L[t]:
            weights[s]+=1
            weights[a]+=1
            m+=1
        else:
            weights[t]+=1
    return sum(w*v for w,v in zip(weights,L))-m*K,m,weights


class Separator:
    def __init__(self,data,arm,log):
        self.log = log
        self.multi = arm in ('DM','BM','BS')
        res = Resources(data.inst)
        self.Q = res.demand
        self.H = len(data.inst.post_days)
        self.daily = {}
        rows = [(t,r,h,E,end,c) for t,r,h,E,end,c,g in res.rows if max(q for d,q in g)==1]
        for w,s in data.inst.scenarios.items():
            cap = {r:[0,*accumulate(v)] for r,v in s.post_caps.items()}
            self.daily[w] = [(t,ceil(E-cap[r][end],h),c) for t,r,h,E,end,c in rows
                             if E>cap[r][end]]

    def profile(self,w,stock):
        L,terms = [0]*self.H,[None]*self.H
        for t,rhs,c in self.daily[w]:
            loss = rhs-sum(q*stock.get(s,0) for s,q in c)
            if loss>L[t]:
                L[t],terms[t] = loss,(rhs,c)
        return L,terms

    def row(self,w,profile,K,delay=True):
        L,terms = profile
        P = max(L)
        if P>K:
            rhs,c = terms[L.index(P)]
            return Cut((w,'service'),-1,0,c,rhs-self.Q)
        if not delay or not P:
            return None
        V = sum(max(0,v-(L[t-1] if t else 0)) for t,v in enumerate(L))
        old = anchor(L,K)
        eligible = self.multi and P<K<V
        value,m,weights = separate(L,K) if eligible else old
        require(value>=old[0],'weaker bound')
        self.log(dict(event='profile',track=w,P=P,K=K,V=V,dp=eligible,gain=value-old[0]))
        if value<=0:
            return None
        rhs,coef = -m*self.Q,{}
        for weight,item in zip(weights,terms):
            if weight and item:
                a,c = item
                rhs += weight*a
                for s,v in c:
                    coef[s] = coef.get(s,0)+weight*v
        return Cut((w,'multi' if eligible else 'anchor'),-m,1,tuple(sorted(coef.items())),rhs)

    def static(self):
        base = {w:self.profile(w,{}) for w in self.daily}
        common = max(max(L) for L,_ in base.values())
        for w,profile in base.items():
            for k in sorted({0,max(profile[0]),common}):
                yield self.row(w,profile,k)

    def violated(self,task,plan,stock):
        hits = []
        for w in self.daily:
            if w in task.tracks:
                continue
            c = self.row(w,self.profile(w,stock),self.Q-plan.z,bool(task.locks))
            if c:
                gap = c.violation(plan.z,plan.b,stock)
                if gap>0:
                    hits.append((not c.b,gap,w,c))
        return max(hits)[-1] if hits else None


def progress(data,arm,log):
    require(arm in ARMS and data.clock==START and not data.lifetime
            and data.inst.terminal.id!='Strict Mixed','unsupported input')
    root = data.identity()
    mapping = lccg.representatives(data.inst)
    tracks = tuple(w for w,j in mapping.items() if w==j)
    reduced = lccg.Request(tracks,(),()).subset(data)
    log(dict(event='candidate',root=root,arm=arm,mapping=mapping))

    def record(e):
        if e['event']=='lock':
            require(data.identity()==root,'root drift')
            plans = {w:tuple(dict(p) for p in e['responses'][j]) for w,j in mapping.items()}
            scores,tr = joint_objectives(data.inst,dict(e['prep']),plans)
            require(scores[:len(e['locks'])]==e['locks'],'full panel mismatch')
            e['traces'] = {w:(t.on_time,t.backlog_vehicle_days) for w,t in tr.items()}
        log(e)

    bank = arm.startswith('B')
    core = adaptive(reduced,record) if bank else lccg.progress(reduced,arm[0],record)
    cuts,seen,attempted = [],set(),set()

    def add(c,origin):
        if c is None:
            return
        key = c.z,c.b,c.stock,c.rhs
        if key not in seen:
            cuts.append(c)
            seen.add(key)
            log(dict(event='added',origin=origin,row=c))
        else:
            require(origin!='dynamic','violated existing row')
            log(dict(event='duplicate',origin=origin,row=c))

    if len(arm)>1:
        t = perf_counter()
        sep = Separator(reduced,arm,log)
        for c in sep.static():
            add(c,'static')
        log(dict(event='setup',seconds=perf_counter()-t))
    task = next(core)
    while True:
        for c in task.cuts:
            if c not in cuts:
                add(c,'legacy')
        master = task.fixed is None
        q = replace(task,cuts=tuple(cuts)) if master else task
        require(master or not q.cuts,'oracle contaminated')
        plan,parent = yield q
        key = q.tracks,q.locks
        if master and arm in ('BJ','BM') and plan is not None and key not in attempted:
            attempted.add(key)
            t = perf_counter()
            stock = replay(data.inst,'PRE',plan.prep,{}).terminal
            c = sep.violated(q,plan,stock)
            log(dict(event='separation',seconds=perf_counter()-t,parent=parent,hit=c))
            if c:
                add(c,'dynamic')
                continue
        try:
            task = core.send((plan,parent) if bank else plan)
        except StopIteration as done:
            return done.value


def requests(data,arm,env,emit):
    build,snap = lccg.build,snapshot
    if data.inst.case=='A':
        import full
        require(data.identity()==full.FROZEN['Full']['identity'],'unknown application')
        build,snap = full.build,full.snapshot
    parent = None
    root = data.identity()

    def log(e):
        nonlocal parent
        item = normalized(dict(e,parent=parent))
        parent = semantic_hash(item)
        emit(dict(item,digest=parent))

    gen = progress(data,arm,log)
    q = next(gen)
    while True:
        d = build(data,q,env)
        try:
            before = snap(d)
            m = d.model
            log(dict(event='request',task=q,input=d.identity,matrix=before[3]))
            require(m.Status==1,'nonfresh model')
            yield m
            require(data.identity()==root and snap(d)[3]==before[3],'identity drift')
            plan = lccg.accept(d,before,q)
            require(plan is not None or q.fixed is not None,'infeasible master')
            log(dict(event='response',status=m.Status,fingerprint=m.Fingerprint,runtime=m.Runtime,
                     nodes=m.NodeCount,objective=m.ObjVal if plan else None,
                     bound=m.ObjBoundC if plan else None,gap=m.MIPGap if plan else None,
                     residuals=[m.IntVio,m.ConstrVio,m.BoundVio] if plan else None,
                     values=list(map(round,m.getAttr('X'))) if plan else None))
        except Exception as exc:
            log(dict(event='stop',reason=str(exc)))
            raise
        finally:
            d.model.dispose()
        try:
            q = gen.send((plan,parent))
        except StopIteration as done:
            return done.value

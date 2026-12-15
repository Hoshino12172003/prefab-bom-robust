"""Finite integer scenario addition. The external dispatch boundary is intentionally absent."""
from dataclasses import dataclass, replace

from .adapter import require
from .bom_cuts import Resources
from .direct_input import START
from .direct_preflight import semantic_hash
from .verification import joint_objectives, replay

METHODS = ('D','G','G+D','G+D+R','G+D+R+J')


def representatives(i):
    # Same instance, only start-capacity tables vary. Compare the full effective RHS.
    loss = {w:{(r,t):q-v for r,row in i.post_nominal_caps.items()
               for t,(q,v) in enumerate(zip(row,s.post_caps[r])) if q>v}
            for w,s in i.scenarios.items()}
    retained = []
    mapping = {}
    for w in sorted(loss,key=lambda k:-sum(loss[k].values())):
        parent = next((j for j in retained if all(loss[j].get(k,0)>=n
                       for k,n in loss[w].items())),None)
        if parent is None:
            retained.append(w)
            parent = w
        mapping[w] = parent
    return {w:mapping[w] for w in i.scenarios}


@dataclass(frozen=True)
class Request:
    tracks: tuple
    locks: tuple
    cuts: tuple
    fixed: tuple | None = None   # None means master; () is an actual zero policy
    target: tuple | None = None

    def subset(self,data):
        return replace(data,inst=replace(data.inst,scenarios={
            w:data.inst.scenarios[w] for w in self.tracks}))


@dataclass
class Plan:
    prep: dict
    responses: dict
    z: int
    b: int


def progress(data,method,record):
    """Internal transition engine. Only the native adapter can accept solver attributes."""
    require(method in METHODS and data.clock==START,'method or clock')
    root = data.identity()
    i = data.inst
    require(not data.lifetime and i.terminal.id!='Strict Mixed','unsupported contract or policy')
    mapping = (representatives(i) if '+D' in method else {w:w for w in i.scenarios})
    panel = tuple(w for w,j in mapping.items() if w==j)
    active = panel if method=='D' else panel[:1]
    cuts,locks = (),()
    resource = Resources(i) if '+R' in method else None
    max_bd = sum(o.quantity*(len(i.post_days)-o.due) for o in i.orders.values())
    record(dict(event='input',identity=root,method=method,representatives=mapping))
    for level in range(3):
        while True:
            task = Request(active,locks,cuts)
            answer = yield task
            if answer is None:
                require(not locks,'infeasible after prior global certificate')
                record(dict(event='infeasible',tracks=active))
                return None
            prep = answer.prep
            z,b = answer.z,(max_bd if level==0 else answer.b)
            require((z,b)[:level]==locks,'incorrect objective lock')
            plans = dict(answer.responses)
            require(set(plans)==set(active),'missing master response')
            boundary = replay(i,'PRE',prep,{}).terminal
            for w in panel:
                if w in active:
                    continue
                cut = resource.first(w,z,b,boundary) if resource else None
                if cut is None and '+J' in method:
                    cut = resource.first(w,z,b,boundary,joint=True)
                if cut is not None:
                    violation = cut.violation(z,b,boundary)
                    require(violation>0,'invalid cut')
                    cuts += (cut,)
                    record(dict(event='cut',cut=cut,violation=violation))
                    break
                trial = yield Request((w,),locks,(),tuple(sorted(prep.items())),(z,b))
                if trial is None:
                    break
                require(trial.prep==prep and set(trial.responses)=={w},'wrong policy or track')
                plans.update(trial.responses)
            else:
                full = {w:plans[j] for w,j in mapping.items()}
                scores,traces = joint_objectives(i,prep,full,on_time_floor=z,backlog_ceiling=b)
                require(scores[:min(level+1,2)]==(z,b)[:min(level+1,2)],'envelope mismatch')
                require(root==data.identity(),'input drift')
                locks += (scores[level],)
                record(dict(event='lock',locks=locks,tracks=active,prep=sorted(prep.items()),
                            responses={w:[sorted(x.items()),sorted(y.items())] for w,(x,y) in plans.items()},
                            label='FEASIBLE_TRACE_NOT_EXACT_Q',
                            traces={w:(v.on_time,v.backlog_vehicle_days) for w,v in traces.items()}))
                break
            require(w not in active,'duplicate violation')
            active += (w,)
            record(dict(event='add',track=w,level=level+1))
    return locks


def build(data,task,env):
    from .direct_milp import Direct, gp
    d = Direct(task.subset(data),env)
    try:
        if task.fixed is None:
            for value in task.locks:
                d._advance(value)
            for j,c in enumerate(task.cuts):
                require(sum(abs(v) for v in [c.rhs,c.z,c.b,*(a for _,a in c.stock)])<2**53,
                        'unsafe cut coefficient')
                lhs = c.z*d.z+c.b*d.b+gp.quicksum(a*d.v['I','PRE',0,s] for s,a in c.stock)
                d._row(('joint_cut',j),lhs>=c.rhs)
        else:
            fixed = dict(task.fixed)
            for key,v in d.v.items():
                if key[:2]==('x','PRE'):
                    d._row(('fixed',*key[2:]),v==fixed.pop(key[2:],0))
            require(not fixed,'foreign PRE start')
            z,b = task.target
            d._row(('target_service',),d.z>=z)
            d._row(('target_delay',),d.b<=b)
        d.model.update()
        return d
    except BaseException:
        d.model.dispose()
        raise


def accept(d,snap,task):
    """Native status only. A submaster may strictly exceed a prior global threshold."""
    from gurobipy import GRB
    m = d.model
    if m.Status==GRB.INFEASIBLE:
        require(m.SolCount==0,'inconsistent infeasibility')
        return None
    require(m.Status==GRB.OPTIMAL and m.SolCount>0 and m.MIPGap==0,'unknown or open bound')
    require(m.ConstrVio<=1e-8 and m.BoundVio<=1e-8 and m.IntVio<=1e-9,'solver residual')
    return verify_vector(d,snap,task,m.getAttr('X'),m.ObjVal,m.ObjBoundC)


def verify_vector(d,snap,task,raw,objective,bound):
    # Feasibility and arithmetic only. This function never certifies solver status.
    from .direct_check import residuals,witness
    from math import isfinite
    require(all(isfinite(v) and abs(v-round(v))<=1e-9 for v in raw),'noninteger')
    values = list(map(round,raw))
    require(not residuals(snap,values),'exact matrix residual')
    ticks = sum(col[2]*v for col,v in zip(snap[0],values))
    require(abs(ticks)<2**53 and all(abs(x-ticks)<=1e-8 for x in (objective,bound)),
            'unclosed objective')
    prep,plans = {},{w:({}, {}) for w in task.tracks}
    for key,v in zip(d.v,values):
        if v and key[0] in ('x','y'):
            kind,w,t,k = key
            dst = prep if w=='PRE' else plans[w][int(kind=='y')]
            dst[t,k] = v
    ledger,levels,_ = witness(d.data,prep,plans)
    require(all(ledger.get(k,0)==v for k,v in zip(d.v,values) if k[0] not in ('z','b')),
            'state replay')
    z,b = values[d.z.index],values[d.b.index]
    require(z<=levels[0] and b>=levels[1],'envelope')
    if task.fixed is None:
        require((z,b)[:len(task.locks)]==task.locks,'lock')
        require(ticks==(z,b,levels[2]*d.scale)[len(task.locks)],'wrong objective')
    else:
        require(prep==dict(task.fixed) and z>=task.target[0] and b<=task.target[1],'oracle')
    return Plan(prep,plans,z,b)


def requests(data,method,env,emit):
    """Yield each built model to a future authorized runner, read it back on resume."""
    from .direct_check import matrix
    from .direct_preflight import normalized
    parent = None

    def record(row):
        nonlocal parent
        entry = normalized(dict(row,parent=parent))
        parent = semantic_hash(entry)
        emit(dict(entry,digest=parent))

    engine = progress(data,method,record)
    task = next(engine)
    while True:
        d = build(data,task,env)
        try:
            snap = matrix(d)
            record(dict(event='request',input=d.identity,task=task,matrix=snap[3]))
            yield d.model
            require(matrix(d)[3]==snap[3] and d.data.identity()==d.identity,'matrix/input drift')
            result = accept(d,snap,task)
            m = d.model
            record(dict(event='response',status=m.Status,fingerprint=m.Fingerprint,
                        runtime=m.Runtime,gap=None if result is None else m.MIPGap,
                        residuals=None if result is None else (m.IntVio,m.ConstrVio,m.BoundVio),
                        objective=None if result is None else m.ObjVal,
                        bound=None if result is None else m.ObjBoundC,
                        values=None if result is None else list(map(round,m.getAttr('X')))))
        except Exception as err:
            record(dict(event='stop',reason=str(err)))
            raise
        finally:
            d.model.dispose()
        try:
            task = engine.send(result)
        except StopIteration as done:
            return done.value

"""Research generator. No solver invocation, no execution permission."""
from collections import Counter
from time import perf_counter
from prefab_v301 import lccg
from prefab_v301.adapter import InputError, require
from prefab_v301.direct_preflight import normalized, semantic_hash
from prefab_v301.verification import joint_objectives, replay
from pool import Pool, snapshot


class Bank:
    """Only constructive primal witnesses, scoped to one immutable panel."""
    def __init__(self,i):
        self.i = i
        self.rows = {}

    def add(self,w,plan,stock,parent):
        tr = replay(self.i,'POST',*plan,scenario=w,protection=stock)
        x,y = plan
        load = Counter()
        for (t,a),n in x.items():
            for r,u in self.i.activities[a].uses:
                load[r,t] += n*u
        key = semantic_hash([sorted(x.items()),sorted(y.items())])
        self.rows[key] = (tr.on_time,tr.backlog_vehicle_days,load,(dict(x),dict(y)),parent,w)

    def find(self,w,z,b,stock):
        caps = self.i.scenarios[w].post_caps
        for key,(otd,bd,load,plan,parent,src) in reversed(self.rows.items()):
            if otd<z or bd>b or any(n>caps[r][t] for (r,t),n in load.items()):
                continue
            try:
                tr = replay(self.i,'POST',*plan,scenario=w,protection=stock)
            except InputError:
                continue
            require((tr.on_time,tr.backlog_vehicle_days)==(otd,bd),'witness drift')
            return plan,dict(source=src,parent_response=parent,trace=key,otd=otd,bd=bd)
        return None


def adaptive(data,record,arm='adaptive'):
    i = data.inst
    mapping = lccg.representatives(i)
    panel = [w for w,j in mapping.items() if w==j]
    active,locks,cuts = (panel[0],),(),()
    rows,bank = lccg.Resources(i),Bank(i)
    max_bd = sum(o.quantity*(len(i.post_days)-o.due) for o in i.orders.values())
    record(dict(event='input',identity=data.identity(),method=arm,representatives=mapping))
    for level in range(3):
        while True:
            ans,parent = yield lccg.Request(active,locks,cuts)
            if ans is None:
                require(not locks,'lost predecessor')
                return None
            prep = ans.prep
            terminal = replay(i,'PRE',prep,{}).terminal
            z,b = ans.z,ans.b if level else max_bd
            require((z,b)[:level]==locks and set(ans.responses)==set(active),'master mismatch')
            plans = dict(ans.responses)
            for w,p in plans.items():
                bank.add(w,p,terminal,parent)
            pending = [w for w in panel if w not in active]
            # Test all necessary conditions before issuing even one integer request.
            violations = []
            for w in (() if arm=='no_bounds' else pending):
                c = rows.first(w,z,b,terminal) or rows.first(w,z,b,terminal,joint=True)
                if c is not None:
                    v = c.violation(z,b,terminal)
                    require(v>0,'invalid rejection')
                    violations.append((v,w,c))
            if violations:
                _,w,c = max(violations,key=lambda r:(r[0],r[1]))
                cuts += (c,)
                record(dict(event='cut',cut=c,violated=len(violations)))
            else:
                while pending:
                    for w in pending.copy():
                        hit = None if arm=='no_reuse' else bank.find(w,z,b,terminal)
                        if hit:
                            plans[w],info = hit
                            pending.remove(w)
                            record(dict(event='reuse',track=w,target=(z,b),master=parent,**info))
                    if not pending:
                        break
                    # Rank remaining tracks by overload of the closest service-qualified flow.
                    def pressure(w):
                        cap = i.scenarios[w].post_caps
                        return min((sum(max(0,n-cap[r][t]) for (r,t),n in load.items())
                                    for a,d,load,*_ in bank.rows.values() if a>=z and d<=b),default=0)
                    w = pending[0] if arm=='no_rank' else max(pending,key=pressure)
                    trial,source = yield lccg.Request((w,),locks,(),tuple(sorted(prep.items())),(z,b))
                    if trial is None:
                        break
                    require(trial.prep==prep and set(trial.responses)=={w},'wrong oracle')
                    bank.add(w,trial.responses[w],terminal,source)
                    plans.update(trial.responses)
                    pending.remove(w)
                if not pending:
                    full = {k:plans[v] for k,v in mapping.items()}
                    scores,tr = joint_objectives(i,prep,full,on_time_floor=z,backlog_ceiling=b)
                    n = min(level+1,2)
                    require(scores[:n]==(z,b)[:n],'envelope')
                    locks += (scores[level],)
                    record(dict(event='lock',locks=locks,tracks=active,prep=sorted(prep.items()),
                                responses={w:[sorted(x.items()),sorted(y.items())] for w,(x,y) in plans.items()},
                                label='FEASIBLE_TRACE_NOT_EXACT_Q',
                                traces={w:(v.on_time,v.backlog_vehicle_days) for w,v in tr.items()}))
                    break
            require(w not in active,'duplicate')
            active += (w,)
            record(dict(event='add',track=w,level=level+1))
    return locks


def requests(data,method,env,emit):
    """Same C-v1 ARSR and snapshot path for D, G, G+D+R+J and adaptive."""
    from arsr import reduce_panel
    from dispatch import expand
    require(method in ('D','G','G+D+R+J','adaptive','no_rank','no_bounds','no_reuse'),'arm')
    start = perf_counter()
    root = data.identity()
    reduced,safe,proof = reduce_panel(data)
    pool = Pool(reduced,env)
    mapping = {}
    parent = None

    def log(row):
        nonlocal parent
        if row['event']=='input':
            mapping.update(row['representatives'])
        if row['event']=='lock':
            require(data.identity()==root,'input drift')
            row['traces'] = expand(data.inst,normalized(row),mapping,safe)
        body = normalized(dict(row,parent=parent))
        parent = semantic_hash(body)
        emit(dict(body,digest=parent))
    log(dict(event='screen',method=method,root=root,proof=proof,seconds=perf_counter()-start,
             witnesses={w:[sorted(x.items()),sorted(y.items())] for w,(x,y) in safe.items()}))
    uses_bank = method=='adaptive' or method.startswith('no_')
    engine = adaptive(reduced,log,method) if uses_bank else lccg.progress(reduced,method,log)
    try:
        q = next(engine)
        if method=='no_bounds' and data.inst.experiment_id=='C-S-02-R128':
            from recover import first
            plan,digest=first(pool,q,root)
            log(dict(event='resume',source=digest,previous_calls=1))
            q=engine.send((plan,digest))
        while True:
            t = perf_counter()
            d = pool.get(q)
            t1 = perf_counter()
            snap = snapshot(d)
            log(dict(event='request',task=q,input=d.identity,matrix=snap[3],
                     model_s=t1-t,snapshot_s=perf_counter()-t1))
            require(d.model.Status==1,"model not loaded")
            yield d.model
            require(snapshot(d)[3]==snap[3] and d.identity==d.data.identity(),'drift')
            before_accept = perf_counter()
            ans = lccg.accept(d,snap,q)
            m = d.model
            log(dict(event='response',verify_s=perf_counter()-before_accept,
                     residuals=(m.IntVio,m.ConstrVio,m.BoundVio) if ans else None,status=m.Status,runtime=m.Runtime,fingerprint=m.Fingerprint,
                     bound=m.ObjBoundC if ans else None,objective=m.ObjVal if ans else None,
                     gap=m.MIPGap if ans else None,values=list(map(round,m.getAttr('X'))) if ans else None))
            try:
                q = engine.send((ans,parent) if uses_bank else ans)
            except StopIteration as done:
                return done.value
    except Exception as err:
        log(dict(event='stop',reason=str(err)))
        raise
    finally:
        pool.close()

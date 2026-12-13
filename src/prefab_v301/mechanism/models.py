"""Build-only Case B extensions. No solver dispatch or automatic certification."""
from dataclasses import dataclass, replace
from fractions import Fraction

import gurobipy as gp
from gurobipy import GRB

from ..adapter import require
from ..direct_milp import Direct
from ..direct_preflight import semantic_hash
from .inputs import DOMAINS


def shared_keys(d, tags=True):
    return {key for key in d.v if key[1:2] == ("PRE",) or (tags and key[0]=="tag")}


def _labels(d):
    """Trace only PRE G. Residual physical flow is the unlabelled pool."""
    i = d.data.inst
    u,t = ("U","G"), ("T","G")
    ship = i.activities["SHIP_G"]
    require(ship.inputs==((u,1),) and ship.outputs==((t,1),) and ship.lead==1
            and {a.id for a in i.activities.values() if any(s in (u,t) for s,_ in a.inputs)}
            == {"MAKE_A","MAKE_B","SHIP_G"}
            and all(i.activities["MAKE_"+p].inputs==((t,1),)
                    and i.activities["MAKE_"+p].outputs==((("T","M_"+p),1),) for p in "AB"),
            "unverified G path")
    tags = {}
    for s in (u,t):
        for p in "AB":
            tags[s,p] = d._var(("tag",s,p),i.state_caps[s])
        d._row(("assign",s), tags[s,"A"]+tags[s,"B"] == d.v["I","PRE",0,s])
    for w in i.scenarios:
        on_hand = {key:gp.LinExpr(x) for key,x in tags.items()}
        inbound = dict(A=0,B=0)
        for day in i.post_days:
            sent = {}
            for p in "AB":
                on_hand[t,p] += inbound[p]
                for aid,s in (("SHIP_G",u),("MAKE_"+p,t)):
                    x = d.v.get(("x",w,day,aid))
                    if x is None:
                        continue
                    q = d._var(("tracked",w,day,aid,p),i.state_caps[s])
                    on_hand[s,p] -= q
                    d._row(("available",w,day,s,p), on_hand[s,p] >= 0)
                    if s==u:
                        sent[p] = q
                    else:
                        d._row(("portion",w,day,p), q <= x)
            if sent:
                d._row(("shipped",w,day), sent["A"]+sent["B"] <= d.v["x",w,day,"SHIP_G"])
            inbound = sent
            for s in (u,t):
                d._row(("outside",w,day,s), on_hand[s,"A"]+on_hand[s,"B"] <= d.v["I",w,day,s])


def build(data, env, mode="ADAPTIVE_USE", physical=None, labels=None):
    """Supply all PRE keys to freeze physical policy; omit labels to choose jointly."""
    require(mode in ("ADAPTIVE_USE","FIXED_USE") and data.inst.case=="B"
            and data.inst.terminal.id in DOMAINS, "domain or use mode")
    require(labels is None or (mode=="FIXED_USE" and physical is not None), "label scope")
    d = Direct(data,env)
    try:
        if data.inst.terminal.id=="ZERO":
            for key in sorted(shared_keys(d)):
                if key[0]=="x":
                    d._row(("zero",*key), d.v[key]==0)
        if mode=="FIXED_USE":
            _labels(d)
        d.model.update()
        for mapping,keys in ((physical,shared_keys(d,False)),(labels,shared_keys(d)-shared_keys(d,False))):
            if mapping is not None:
                require(mapping.keys()==keys, "incomplete or foreign policy")
                for key,n in sorted(mapping.items()):
                    require(type(n) is int and 0<=n<=d.v[key].UB,"invalid fixed quantity")
                    d._row(("fixed",*key), d.v[key]==n)
        d.identity = semantic_hash([d.identity,mode, None if physical is None else sorted(physical.items()),
                                    None if labels is None else sorted(labels.items())])
        d.model.update()
        return d
    except Exception:
        d.model.dispose()
        raise


@dataclass(frozen=True)
class Evidence:
    # Input from a separately audited controller. No assertion of provenance here.
    task: str
    status: str
    value: int
    bound: int

    def read(self, task):
        require(self.task==task and self.status=="OPTIMAL" and type(self.value) is int
                and self.value>=0 and self.value==self.bound,"unclosed or foreign evidence")
        return self.value


def policy_id(data, mode, policy):
    return semantic_hash([data.identity(),mode,sorted(policy.items())])


def scenario(data, env, mode, policy, w, metric, evidence=None):
    """Single recourse block. Policy must contain explicit zeros and any labels."""
    require(w in data.inst.scenarios and metric in ("Q","D_lex","D_robust"),"scenario task")
    sub = replace(data, inst=replace(data.inst,scenarios={w:data.inst.scenarios[w]}))
    physical = {k:n for k,n in policy.items() if k[0]!="tag"}
    tags = {k:n for k,n in policy.items() if k[0]=="tag"}
    require(mode=="FIXED_USE" or not tags,"unexpected tags")
    base = policy_id(data,mode,policy)
    floor = None
    if metric!="Q":
        require(isinstance(evidence,Evidence),"missing service certificate")
        floor = evidence.read(semantic_hash([base,w,"Q",None]) if metric=="D_lex"
                              else semantic_hash([base,"robust_L1"]))
    d = build(sub,env,mode,physical,tags if mode=="FIXED_USE" else None)
    d.identity = semantic_hash([base,w,metric,floor])
    if floor is None:
        d.model.setObjective(d.otd[w],GRB.MAXIMIZE)
    else:
        row = d.otd[w]==floor if metric=="D_lex" else d.otd[w]>=floor
        d._row(("service",metric), row)
        d.model.setObjective(d.bd[w],GRB.MINIMIZE)
    d.model.update()
    return d


def reconcile(data, mode, policy, levels, records):
    """Each record is (Q, D_lex, D_robust); caller supplies audited joint levels."""
    base = policy_id(data,mode,policy)
    require(records.keys()==data.inst.scenarios.keys(),"scenario coverage")
    scores = {}
    z,b = levels
    for w,(q,lex,robust) in records.items():
        v = q.read(semantic_hash([base,w,"Q",None]))
        l = lex.read(semantic_hash([base,w,"D_lex",v]))
        r = robust.read(semantic_hash([base,w,"D_robust",z]))
        require(r<=l and (v!=z or r==l),"incompatible BD")
        scores[w] = (v,l,r)
    require(min(x[0] for x in scores.values())==z and max(x[2] for x in scores.values())==b,
            "joint levels mismatch")
    return scores


def extremum(d, proofs, field, sense):
    """Fresh joint matrix. Prefix values in integer units (L3 in ticks)."""
    require(1<=len(proofs)<=3 and not d.locks and ("service","D_lex") not in d.rows
            and ("service","D_robust") not in d.rows and sense in (GRB.MINIMIZE,GRB.MAXIMIZE),
            "objective face")
    p = d.data.inst.terminal
    states = {"g":p.shared,"m":p.modules}.get(field,{field})
    require(states <= p.shared | p.modules,"invalid location")
    prefix = []
    for proof,expr in zip(proofs,(d.z,d.b,d.cost)):
        prefix.append(proof.read(semantic_hash([d.identity,"level",prefix])))
        d._row(("face",len(prefix)),expr==prefix[-1])
    d.model.setObjective(gp.quicksum(d.v["I","PRE",0,s] for s in sorted(states)),sense)
    d.identity = semantic_hash([d.identity,prefix,field,sense])
    d.model.update()


def classify(results, level):
    """Same-panel certified tuples, or INFEASIBLE. P1/P2 include zero."""
    require(level in (1,2,3),"level")
    def key(p):
        row = results.get(p)
        if row=="INFEASIBLE":
            return None
        if (not isinstance(row,tuple) or len(row)<level
                or any(type(x) not in (int,Fraction) or x<0 for x in row[:level])):
            return "?"
        return (-row[0],*row[1:level])
    values = {p:key(p) for p in DOMAINS}
    if "?" in values.values():
        return "UNRESOLVED"
    target = values["OPEN"]
    feasible = [values[p] for p in ("P1","P2","P3") if values[p] is not None]
    if target!=min(feasible,default=None):
        return "UNRESOLVED"
    if values["ZERO"] is not None and any(values[p] is None or values[p]>values["ZERO"] for p in ("P1","P2")):
        return "UNRESOLVED"
    if target is None:
        return "INFEASIBLE"
    if target==values["ZERO"]:
        return "ZERO_PROTECTION_OPTIMAL"
    winners = [v for p,v in zip(("P1","P2","P3"),("PURE_GENERIC_STRICT","PURE_DEDICATED_STRICT","MIXED_STRICT"))
               if values[p]==target]
    return winners[0] if len(winners)==1 else "MULTIPLE_OPTIMAL_FORMS"

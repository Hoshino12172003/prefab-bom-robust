"""Exhaustive references restricted to tiny synthetic battery-chain fixtures.

This module is not the full-network Oracle and cannot consume case-study data.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from prefab_v25.data import Arc, Network, Group, Order, CELL, PACK, PROD, T1, OEM, COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC
from .schema import SYNTHETIC, BOM, Policy, Plan, rational, integer
from .preparation import replay, cost_ledger, aggregate_feasible, jit_plan, structural_bounds


@dataclass(frozen=True)
class MicroRecourse:
    dues: tuple[int, ...] = (3,)
    production_caps: tuple[int, ...] = (1,1,1)
    transport_caps: tuple[int, ...] = (1,1,1)
    scope: str = SYNTHETIC

    def __post_init__(self):
        if self.scope != SYNTHETIC or not 1 <= len(self.production_caps) <= 4 or len(self.dues) > 4:
            raise ValueError("exhaustive verification restricted to synthetic H<=4,D<=4")
        if len(self.transport_caps) != len(self.production_caps):
            raise ValueError("post-capacity dimensions")
        for q in (*self.production_caps,*self.transport_caps):
            integer(q)
        if any(type(d) is not int or not 1 <= d <= len(self.production_caps) for d in self.dues):
            raise ValueError("synthetic order deadline outside horizon")

    @property
    def periods(self):
        return tuple(range(1,len(self.production_caps)+1))

    def network(self):
        periods = self.periods
        groups = tuple(Group("G"+str(due),tuple(Order("S"+str(i),"zp8",due,((PACK,1),))
                       for i,d in enumerate(self.dues) if d == due)) for due in sorted(set(self.dues)))
        cap = lambda values:dict(zip(periods,values))
        arcs = (Arc(OEM,"zp8",0,dict.fromkeys(periods,len(self.dues)),{g.id:((PACK,1),) for g in groups}),
                Arc(*COMPONENT_ARC,20,dict.fromkeys(periods,0),{item:((item,1),) for item in CELL}),
                Arc(*PRODUCTION_ARC,1,cap(self.production_caps),{PACK:tuple(zip(CELL,BOM))}),
                Arc(*TRANSPORT_ARC,1,cap(self.transport_caps),{PACK:((PACK,1),)}))
        bounds = {(PROD,item):(0,1000) for item in CELL} | {(T1,PACK):(0,1000),(OEM,PACK):(0,1000)}
        return Network(periods,arcs,groups,{},(),(),{}, {},bounds,None)


def enumerate_plans(spec, costs, mode, max_visits=300000):
    spec.numeric()
    costs.numeric(mode)
    if spec.scope != SYNTHETIC or spec.window > 24 or spec.material_bound > 4:
        raise ValueError("finite enumeration requires synthetic W<=24 and material_bound<=4")
    limit = structural_bounds(spec)["N"]
    if mode == "P0":
        for c,t,o in product(range(limit+1),repeat=3):
            policy = Policy(c,t,o)
            if aggregate_feasible(spec,policy):
                plan = jit_plan(policy)
                prepared = replay(spec,plan)
                if cost_ledger(costs,mode,prepared)["total"] <= spec.budget:
                    yield plan
        return
    visits = 0
    def walk(s,c,t1,o,used_n,used_p,used_f,u,p,f):
        nonlocal visits
        visits += 1
        if visits > max_visits:
            raise RuntimeError("enumeration limit reached; no completeness certificate")
        if s == 0:
            plan = Plan(tuple(sorted(u.items())),tuple(sorted(p.items())),tuple(sorted(f.items())))
            try:
                prepared = replay(spec,plan)
            except ValueError:
                return
            if cost_ledger(costs,mode,prepared)["total"] <= spec.budget:
                yield plan
            return
        c += u.get(s-20,0)
        t1 += p.get(s-1,0)
        o += f.get(s-1,0)
        nu_max = limit-used_n if s+20 <= 0 else 0
        np_max = min(c,spec.production-used_p,spec.production_rate if spec.production_rate is not None else spec.production)
        nf_max = min(t1,spec.transport-used_f,spec.transport_rate if spec.transport_rate is not None else spec.transport)
        for nu,np,nf in product(range(nu_max+1),range(np_max+1),range(nf_max+1)):
            if used_n+nu+rational(costs.alpha)*(used_p+np)+rational(costs.beta)*(used_f+nf) > spec.budget:
                continue
            yield from walk(s+1,c-np,t1-nf,o,used_n+nu,used_p+np,used_f+nf,
                            u|({s:nu} if nu else {}),p|({s:np} if np else {}),f|({s:nf} if nf else {}))
    yield from walk(-spec.window,0,0,0,0,0,0,{},{},{})


def exact_micro_recourse(micro, profile, policy):
    if micro.scope != SYNTHETIC or profile.identity != SYNTHETIC or profile.periods != micro.periods:
        raise ValueError("micro recourse may not evaluate frozen real profiles/networks")
    if policy.totals[0] > 4:
        raise ValueError("synthetic reference bound exceeded")
    @lru_cache(None)
    def search(index,c,t1,o,p_due,f_due,delivered):
        if index == len(micro.periods):
            return delivered.bit_count(),()
        period = micro.periods[index]
        release = int(F(profile.release[index])*policy.C)
        last = int(F(profile.release[index-1])*policy.C) if index else 0
        c += release-last
        t1 += p_due
        o += f_due
        prod = int(F(profile.production[index])*micro.production_caps[index])
        trans = int(F(profile.transport[index])*micro.transport_caps[index])
        masks = [m for m in range(1 << len(micro.dues)) if not m & delivered
                 and m.bit_count() <= o and all(not m & (1<<i) or period <= due for i,due in enumerate(micro.dues))]
        best = (-1,())
        for p,f,mask in product(range(min(c,prod)+1),range(min(t1,trans)+1),masks):
            value,path = search(index+1,c-p,t1-f,o-mask.bit_count(),p,f,delivered|mask)
            if value > best[0]:
                best = value,((period,p,f,mask),*path)
        return best
    return search(0,0,policy.T,policy.O,0,0,0)


@dataclass
class EnumerationResult:
    value: int
    cost: F
    service_optimal: tuple[Policy, ...]
    cost_optimal: tuple[Policy, ...]
    references: dict
    feasible_plans: int

    def coordinate_ranges(self, cost_layer=True):
        policies = self.cost_optimal if cost_layer else self.service_optimal
        return {key:(min(getattr(p,key) for p in policies),max(getattr(p,key) for p in policies)) for key in ("C","T","O")}


def enumerate_reference(spec,costs,micro,profiles,mode="P1",max_visits=300000):
    if not profiles or len({p.name for p in profiles}) != len(profiles):
        raise ValueError("unique synthetic candidate set required")
    records, qcache, count = {},{},0
    for plan in enumerate_plans(spec,costs,mode,max_visits):
        count += 1
        prepared = replay(spec,plan)
        x = prepared.policy
        if x not in qcache:
            qcache[x] = {p.name:exact_micro_recourse(micro,p,x) for p in profiles}
        expense = cost_ledger(costs,mode,prepared)["total"]
        if x not in records or expense < records[x]["cost"]:
            records[x] = dict(cost=expense,plan=plan,post=qcache[x],q=min(q[0] for q in qcache[x].values()))
    if not records:
        raise ValueError("synthetic preparation set empty;not assigned zero service")
    value = max(r["q"] for r in records.values())
    r0 = tuple(sorted(x for x,r in records.items() if r["q"] == value))
    expense = min(records[x]["cost"] for x in r0)
    r1 = tuple(x for x in r0 if records[x]["cost"] == expense)
    return EnumerationResult(value,expense,r0,r1,records,count)


def assignment_certificate(direct,spec,plan,micro,profiles,value):
    """Replay an independently enumerated witness into every direct-model row."""
    model,refs = direct.model,direct.refs
    assignment = dict.fromkeys(model.variables,0)
    def put(expr,value):
        if len(expr.terms) != 1 or expr.constant:
            raise ValueError("not a column reference")
        key,coef = next(iter(expr.terms.items()))
        assignment[key] = F(value)/coef
    prepared = replay(spec,plan)
    for expr,q in zip(refs["x"],(prepared.policy.C,prepared.policy.T,prepared.policy.O)):
        put(expr,q)
    if "starts" in refs:
        for label,mapping in zip(("u","p","f"),plan.mappings()):
            for t,expr in refs["starts"][label].items():
                put(expr,mapping.get(t,0))
        for t,row in refs["states"].items():
            for state,expr in row.items():
                put(expr,prepared.states[t][state])
            for item,b in zip(CELL,BOM):
                put(refs["components"][t][item],b*prepared.states[t]["C"])
        for state,expr in refs["exposure"].items():
            put(expr,prepared.exposure[state])
    put(refs["z"],value)
    network = micro.network()
    for profile in profiles:
        post = refs["post"][profile.name]
        q,trace = exact_micro_recourse(micro,profile,prepared.policy)
        stock = dict.fromkeys(network.state_keys(),0)
        stock[T1,PACK],stock[OEM,PACK] = prepared.policy.T,prepared.policy.O
        pending,previous = {},0
        for index,(t,p,f,mask) in enumerate(trace):
            k = int(F(profile.release[index])*prepared.policy.C)
            put(post["release"][t],k)
            for item,b in zip(CELL,BOM):
                stock[PROD,item] += b*(k-previous)
            previous = k
            for node,item in stock:
                stock[node,item] += pending.get((node,item,t),0)
            put(post["dispatch"][*PRODUCTION_ARC,PACK,t],p)
            put(post["dispatch"][*TRANSPORT_ARC,PACK,t],f)
            for item,b in zip(CELL,BOM):
                stock[PROD,item] -= b*p
            stock[T1,PACK] -= f
            pending[T1,PACK,t+1] = p
            pending[OEM,PACK,t+1] = f
            for group in network.groups:
                due = group.representative.due
                delivered = sum(bool(mask & (1<<i)) for i,d in enumerate(micro.dues) if d == due)
                put(post["dispatch"][OEM,"zp8",group.id,t],delivered)
                put(post["service"][group.id,t],delivered)
                stock[OEM,PACK] -= delivered
            for key,quantity in stock.items():
                put(post["inventory"][*key,t],quantity)
    return assignment

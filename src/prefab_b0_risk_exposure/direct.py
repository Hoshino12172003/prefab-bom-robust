"""Solver-neutral direct integer model: full preparation and full-network recourse.

There is deliberately no solver adapter or execution entry point in this module.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from prefab_v25.data import CELL, PACK, PROD, T1, OEM, PRODUCTION_ARC, TRANSPORT_ARC, NOMINAL, receipts
from prefab_b0_parametric.linear import LinearModel, Expr
from prefab_b0_parametric.schema import BOM, STATES, rational


def name(prefix,*parts):
    return "|".join((prefix,*map(str,parts)))


@dataclass
class DirectSpecification:
    model: LinearModel
    refs: dict


def build_direct(network, profiles, spec, costs, mode="P1"):
    """Create exact rational columns/rows without importing any optimization API."""
    spec.numeric()
    costs.numeric(mode)
    if mode == "P0" and (spec.production_rate is not None or spec.transport_rate is not None):
        raise ValueError("P0 is Q-only; cannot claim QR equivalence")
    if not profiles or len({p.name for p in profiles}) != len(profiles):
        raise ValueError("explicit nonempty unique uncertainty subset required")
    if any(p.periods != network.periods for p in profiles):
        raise ValueError("risk/network period identity mismatch")
    battery = {*CELL,PACK}
    added = {(node,item):q for (node,item),q in network.initial.items() if item in battery and q}
    ratios = [F(added.get((PROD,item),0),b) for item,b in zip(CELL,(10,6,4))]
    allowed = spec.scope == "DIAGNOSTIC_RESOURCE_RELAXATION_ONLY" and len(added)==3 and len(set(ratios))==1 and ratios[0]>0 and ratios[0].denominator==1
    if (added and not allowed or any(row[2] in battery for row in network.historical)
            or any(item in battery for node,item in network.external)):
        raise ValueError("diagnostic stock requires exact complete-kit allowlist; no battery pipeline/external credits")
    model = LinearModel(metadata=dict(formulation=mode, scope=spec.scope, unit=costs.unit,
        source_sha256=network.source_sha256, profile_identities=[p.identity for p in profiles],
        first_post_period_relative=1, original_post_labels=list(network.periods),
        nonanticipativity="one shared preparation block", solver_execution_authorized=False,
        objective_protocol="max service;fix certified optimum;min same expenditure;retain ties"))
    refs = dict(x=tuple(model.var("x_"+k,ub=spec.material_bound) for k in ("C","T","O")))
    c,t1,o = refs["x"]
    n,p,f = c+t1+o,t1+o,o
    for label,expr,rhs in (("supply",n,spec.supply),("production",p,spec.production),("transport",f,spec.transport)):
        model.row("pre_quota_"+label,expr,"<=",rhs)
    for i,(coef,bound) in enumerate(zip(BOM,spec.components)):
        model.row("pre_component_quota_"+str(i),coef*n,"<=",bound)
    for i,(expr,allowed) in enumerate(zip(refs["x"],spec.allowed)):
        if not allowed:
            model.row("pre_support_"+str(i),expr,"=",0)
    cost = n+rational(costs.alpha)*p+rational(costs.beta)*f
    if mode == "P0":
        for label,expr,threshold in (("C",n,20),("T",p,21),("O",f,22)):
            if spec.window < threshold:
                model.row("pre_window_"+label,expr,"=",0)
    else:
        times = tuple(range(-spec.window,0))
        starts = {}
        for label,lead,quota,rate in (("u",20,spec.material_bound,None),
                                    ("p",1,spec.production,spec.production_rate),
                                    ("f",1,spec.transport,spec.transport_rate)):
            starts[label] = {s:model.var(name("pre",label,s),ub=(min(quota,rate) if rate is not None else quota)
                                         if s+lead <= 0 else 0) for s in times}
        u,pp,ff = (starts[k] for k in ("u","p","f"))
        for label,mapping,total in (("u",u,n),("p",pp,p),("f",ff,f)):
            model.row("pre_total_"+label,sum(mapping.values(),Expr()),"=",total)
        states, components = {}, {}
        for s in range(-spec.window,1):
            row = {k:model.var(name("pre",k,s)) for k in STATES}
            previous = states.get(s-1,dict.fromkeys(STATES,0))
            model.row(name("pre_balance","C",s),row["C"],"=",previous["C"]+u.get(s-20,0)-pp.get(s,0))
            model.row(name("pre_balance","T",s),row["T"],"=",previous["T"]+pp.get(s-1,0)-ff.get(s,0))
            model.row(name("pre_balance","O",s),row["O"],"=",previous["O"]+ff.get(s-1,0))
            for key,mapping,lead in (("U",u,20),("WIP",pp,1),("V",ff,1)):
                model.row(name("pre_pipeline",key,s),row[key],"=",sum((q for r,q in mapping.items() if r <= s < r+lead),Expr()))
            components[s] = {}
            for item,b in zip(CELL,BOM):
                components[s][item] = model.var(name("pre_component",item,s))
                model.row(name("pre_BOM",item,s),components[s][item],"=",b*row["C"])
            states[s] = row
        for key,expr in zip(("C","T","O"),refs["x"]):
            model.row("pre_terminal_"+key,expr,"=",states[0][key])
        for key in ("U","WIP","V"):
            model.row("pre_no_cross_"+key,states[0][key],"=",0)
        exposure = {key:model.var("H_"+key) for key in STATES}
        for key in STATES:
            model.row("exposure_"+key,exposure[key],"=",sum((states[s][key] for s in times),Expr()))
        cost += sum((rational(charge.rate)*exposure[charge.state] for charge in costs.charges),Expr())
        refs.update(starts=starts,states=states,components=components,exposure=exposure)
    model.row("pre_budget",cost,"<=",rational(spec.budget))
    z = model.var("Z",ub=network.demand_weight)
    refs.update(cost=cost,z=z,post={})
    background = receipts(network,NOMINAL)
    keys = network.state_keys()
    for profile in profiles:
        prefix = "post|"+profile.name
        stage = "POST:"+profile.name
        inv = {(*key,s):model.var(name(prefix,"I",*key,s),
                lb=network.inventory_bounds.get(key,(0,None))[0],
                ub=network.inventory_bounds.get(key,(0,None))[1],stage=stage)
                for key in keys for s in network.periods}
        supply = {(*key,s):model.var(name(prefix,"in",*key,s),stage=stage) for key in network.external for s in network.periods}
        dispatch = {(*arc.key,item,s):model.var(name(prefix,"q",*arc.key,item,s),stage=stage)
                    for arc in network.arcs for item in arc.recipes for s in network.periods}
        serve = {(g.id,s):model.var(name(prefix,"y",g.id,s),stage=stage) for g in network.groups for s in network.periods}
        release = {s:model.var(name(prefix,"K",s),stage=stage) for s in network.periods}
        changes = {}
        def change(key,expr):
            changes[key] = changes.get(key,Expr())+expr
        last = 0
        for index,s in enumerate(network.periods):
            a = F(profile.release[index])
            remainder = a.numerator*c-a.denominator*release[s]
            model.row(name(prefix,"floor_lo",s),(-1)*remainder,"<=",0)
            model.row(name(prefix,"floor_hi",s),remainder,"<=",a.denominator-1)
            for item,b in zip(CELL,BOM):
                change((PROD,item,s),b*(release[s]-last))
                bound = network.inventory_bounds.get((PROD,item))
                if bound is not None:
                    model.row(name(prefix,"locked_bound",item,s),inv[PROD,item,s]+b*(c-release[s]),"<=",bound[1])
            last = release[s]
        for arc in network.arcs:
            for index,s in enumerate(network.periods):
                quantities = [dispatch[*arc.key,item,s] for item in arc.recipes]
                factor = profile.production[index] if arc.key == PRODUCTION_ARC else profile.transport[index] if arc.key == TRANSPORT_ARC else F(1)
                model.row(name(prefix,"capacity",*arc.key,s),sum(quantities,Expr()),"<=",F(arc.capacity[s])*factor)
                if (*arc.key,s) in network.group_caps:
                    model.row(name(prefix,"group_cap",*arc.key,s),sum(quantities,Expr()),"<=",network.group_caps[*arc.key,s])
                for item,recipe in arc.recipes.items():
                    key = (*arc.key,item,s)
                    q = dispatch[key]
                    if key in network.product_caps:
                        model.row(name(prefix,"SKU_cap",*key),q,"<=",network.product_caps[key])
                    for child,b in recipe:
                        change((arc.origin,child,s),(-b)*q)
                    if s+arc.lead in network.periods:
                        change((arc.destination,item,s+arc.lead),q)
        service = Expr()
        for group in network.groups:
            model.row(name(prefix,"order_bound",group.id),sum((serve[group.id,s] for s in network.periods),Expr()),"<=",len(group.orders))
            for s in network.periods:
                change((group.representative.node,group.id,s),(-1)*serve[group.id,s])
                if s <= group.representative.due:
                    service += group.representative.weight*serve[group.id,s]
        for node,item in keys:
            last = t1 if (node,item) == (T1,PACK) else o if (node,item) == (OEM,PACK) else network.initial.get((node,item),0)
            for s in network.periods:
                key = (node,item,s)
                model.row(name(prefix,"balance",*key),inv[key],"=",last+background.get(key,0)+supply.get(key,0)+changes.get(key,Expr()))
                last = inv[key]
        model.row(name(prefix,"guarantee"),z,"<=",service)
        refs["post"][profile.name] = dict(inventory=inv,supply=supply,dispatch=dispatch,service=serve,release=release)
    model.objectives = [("max",z),("min",cost)]
    return DirectSpecification(model,refs)

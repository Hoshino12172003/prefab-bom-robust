"""Independent primitive-data witness accounting and integer-lattice checks.

Only standard library imports. No Direct builder, production replay/cost,
legacy recourse, or SDK imports are used by this certifier.
"""
import math
from fractions import Fraction as F
from functools import reduce

STATES = ("C","T","O","U","WIP","V")
COMPONENTS = ("componment_battery1","componment_battery2","componment_battery3")
BOM = (10,6,4)
PROD,T1,OEM,PACK = "battery-supplier_prod","battery-supplier_inv","zp7","BEV"


class CertificationError(ValueError):
    def __init__(self,violations):
        self.violations = violations
        super().__init__(str(violations[:3]))


def certify_witness(context,raw_values,reported_cost=None,scenario_preparation=None):
    """Audit every expected column with independent material and time equations."""
    violations,seen,values = [],set(),{}
    def check(ok,code,variable="",expected=None,actual=None,**where):
        if not ok and len(violations) < 100:
            violations.append(dict(code=code,variable=variable,expected=str(expected),actual=str(actual),**where))
    for key,value in raw_values.items():
        try:
            q = F(str(value));n = round(q)
            check(abs(q-n) <= F("1/1000000000"),"INTEGER_DOMAIN",key,n,q)
            values[key] = n
            check(n >= 0,"NONNEGATIVE_DOMAIN",key,">=0",n)
        except (ValueError,TypeError,OverflowError):
            check(False,"NONFINITE_OR_INVALID_COLUMN",key,"finite integer",value)
            values[key] = 0
    def get(key):
        seen.add(key)
        check(key in values,"MISSING_COLUMN",key,"present",None)
        return values.get(key,0)
    spec,costs,net = context["preparation"],context["costs"],context["network"]
    mode = context["mode"]
    check(spec["qualified_receipt_at_0"] is True,"UNQUALIFIED_TERMINAL_RECEIPT")
    check(costs["unit"] == "NORMALIZED_COMPLETE_10_6_4_KIT_REFERENCE","COST_UNIT_IDENTITY",actual=costs["unit"])
    static = mode == "A"
    legacy = mode == "LEGACY_FIXED_RECOURSE"
    x = tuple(get("x_"+s) for s in ("C","T","O"))
    n,p,f = sum(x),x[1]+x[2],x[2]
    material_bound = int(F(spec["budget"])) if static else min(spec["supply"],*(q//b for q,b in zip(spec["components"],BOM)))
    for s,q,allowed in zip(("C","T","O"),x,spec["allowed"]):
        check(q <= material_bound,"PRE_BOUND","x_"+s,material_bound,q)
        check(allowed or q == 0,"TERMINAL_SUPPORT","x_"+s,0,q)
    if not static:
        for key,q,limit in (("supply",n,spec["supply"]),("production",p,spec["production"]),("transport",f,spec["transport"])):
            check(q <= limit,"PRE_QUOTA",key,limit,q)
        for item,b,limit in zip(COMPONENTS,BOM,spec["components"]):
            check(b*n <= limit,"PRE_BOM_QUOTA",item,limit,b*n,item=item)
    W = spec["window"]
    exposure = dict.fromkeys(STATES,0)
    if legacy:
        # Source preparation is independently certified before a legacy comparison.
        exposure = dict(context["fixed_preparation_exposure"])
        check(list(x) == list(context["fixed_policy"]),"FIXED_POLICY_IDENTITY",expected=context["fixed_policy"],actual=x)
    elif static:
        if costs["charges"]:
            exposure = {s:get("H_"+s) for s in STATES}
            for s,q in (("U",20*n),("WIP",p),("V",f)):
                check(exposure[s] == q,"STATIC_PIPELINE_ACCOUNT","H_"+s,q,exposure[s])
    else:
        if mode == "P0":
            u,pp,ff = ({-20:x[0],-21:x[1],-22:x[2]},{-1:x[1],-2:x[2]},{-1:x[2]})
        else:
            u,pp,ff = ({t:get(f"pre|{k}|{t}") for t in range(-W,0)} for k in ("u","p","f"))
        for kind,events,lead,total,quota,rate in (("u",u,20,n,material_bound,None),("p",pp,1,p,spec["production"],spec["production_rate"]),
                                               ("f",ff,1,f,spec["transport"],spec["transport_rate"])):
            check(sum(events.values()) == total,"PRE_TOTAL",kind,total,sum(events.values()))
            for t,q in events.items():
                check(q == 0 or -W <= t < 0 and t+lead <= 0,"PRE_TIME_BOUNDARY",kind,"completed before reveal",q,period=t)
                check(q <= quota,"PRE_EVENT_QUOTA",kind,quota,q,period=t)
                check(rate is None or q <= rate,"PRE_UNIFORM_RATE",kind,rate,q,period=t)
        for t in range(-W,1):
            row = dict(C=sum(q for s,q in u.items() if s+20 <= t)-sum(q for s,q in pp.items() if s <= t),
                T=sum(q for s,q in pp.items() if s+1 <= t)-sum(q for s,q in ff.items() if s <= t),
                O=sum(q for s,q in ff.items() if s+1 <= t),
                U=sum(q for s,q in u.items() if s <= t < s+20),
                WIP=sum(q for s,q in pp.items() if s <= t < s+1),
                V=sum(q for s,q in ff.items() if s <= t < s+1))
            for s,q in row.items():
                check(q >= 0,"PRE_MATERIAL_AVAILABILITY",s,">=0",q,period=t)
                if mode != "P0":
                    actual = get(f"pre|{s}|{t}")
                    check(actual == q,"PRE_STATE_BALANCE",s,q,actual,period=t)
                if t < 0:
                    exposure[s] += q
            if mode != "P0":
                for item,b in zip(COMPONENTS,BOM):
                    actual = get(f"pre_component|{item}|{t}")
                    check(actual == b*row["C"],"PRE_COMPONENT_BALANCE",item,b*row["C"],actual,period=t,item=item)
        for s,q in zip(("C","T","O"),x):
            check(row[s] == q,"TERMINAL_INVENTORY",s,q,row[s])
        check(all(row[s] == 0 for s in ("U","WIP","V")),"CROSS_REVEAL_PIPELINE",expected=0,actual=row)
        if mode != "P0":
            for s,q in exposure.items():
                actual = get("H_"+s)
                check(actual == q,"EXPOSURE_AREA","H_"+s,q,actual)
        check((exposure["U"],exposure["WIP"],exposure["V"]) == (20*n,p,f),"PIPELINE_EXPOSURE_PARTITION",expected=(20*n,p,f),actual=exposure)
    rates = {}
    expected_kinds = dict(C="NODE_HOLDING",T="NODE_HOLDING",O="NODE_HOLDING",U="TRANSIT_CAPITAL",WIP="WIP_CAPITAL",V="TRANSIT_CAPITAL")
    for charge in costs["charges"]:
        s = charge["state"]
        check(s in STATES and s not in rates,"DUPLICATED_COST_STATE",s,"one exclusive charge",charge)
        check(charge["kind"] == expected_kinds.get(s),"COST_STATE_OWNERSHIP",s,expected_kinds.get(s),charge["kind"])
        rates[s] = F(charge["rate"])
        check(rates[s] >= 0,"NEGATIVE_COST_RATE",s,">=0",rates[s])
    if costs["charges"]:
        check(set(rates) == set(STATES),"INCOMPLETE_EXPLICIT_COST_ACCOUNT",expected=STATES,actual=list(rates))
    alpha,beta = F(costs["alpha"]),F(costs["beta"])
    check(alpha >= 0 and beta >= 0,"NEGATIVE_INCREMENTAL_COST",actual=(alpha,beta))
    ledger = dict(acquisition=F(n),incremental_processing=alpha*p,incremental_transport=beta*f,
                  node_exposure=sum((rates.get(s,F(0))*exposure[s] for s in ("C","T","O")),F(0)),
                  pipeline_exposure=sum((rates.get(s,F(0))*exposure[s] for s in ("U","WIP","V")),F(0)))
    expense = sum(ledger.values(),F(0))
    check(expense <= F(spec["budget"]),"PRE_BUDGET",expected=spec["budget"],actual=expense)
    if reported_cost is not None:
        check(expense == F(str(reported_cost)),"COST_ACCOUNT_OR_DOUBLE_COUNT",expected=expense,actual=reported_cost)
    if scenario_preparation is not None:
        base = {k:v for k,v in values.items() if not k.startswith("post|") and k != "Z"}
        for name,other in scenario_preparation.items():
            check(other == base,"NONANTICIPATIVITY",expected="same full preparation",actual=other,scenario=name)
    periods = tuple(net["periods"])
    initial = {tuple(k):q for k,q in net["initial"]}
    bounds = {tuple(k):tuple(v) for k,v in net["inventory_bounds"]}
    sku_caps = {tuple(k):q for k,q in net["product_caps"]}
    group_caps = {tuple(k):q for k,q in net["group_caps"]}
    external = {tuple(k) for k in net["external"]}
    battery = {*COMPONENTS,PACK}
    addition = context.get("diagnostic_initial_addition")
    if addition is not None:
        check(context.get("diagnostic_scope") == "DIAGNOSTIC_RESOURCE_RELAXATION_ONLY", "DIAGNOSTIC_SCOPE")
        expected = {(PROD,item): b*addition for item,b in zip(COMPONENTS,BOM)}
        actual = {(node,item):q for (node,item),q in initial.items() if item in battery and q}
        check(type(addition) is int and addition > 0 and actual == expected, "DIAGNOSTIC_ADDITION_ALLOWLIST",expected=expected,actual=actual)
    else:
        check(not any(q and item in battery for (node,item),q in initial.items()),"RSP_C_NORMAL_BATTERY_CREDIT",expected=0,actual=initial)
    check(not any(item in battery for node,item in external),"RSP_C_BATTERY_EXTERNAL_ENTRY")
    arcs = net["arcs"]
    leads = {(a["origin"],a["destination"]):a["lead"] for a in arcs}
    background = {}
    for origin,dest,item,depart,q in net["historical"]:
        check(depart < periods[0],"HISTORICAL_DISPATCH_BOUNDARY",item,"before post window",depart)
        check(item not in battery,"RSP_C_BATTERY_HISTORICAL_CREDIT",item,0,q)
        arrival = depart+leads[origin,dest]
        if arrival in periods:
            key = (dest,item,arrival);background[key] = background.get(key,0)+q
    keys = set(initial)|set(bounds)|external
    for _,dest,item,_,_ in net["historical"]:
        keys.add((dest,item))
    keys.update(((PROD,item) for item in COMPONENTS));keys.update(((T1,PACK),(OEM,PACK)))
    for arc in arcs:
        for output,recipe in arc["recipes"].items():
            keys.add((arc["destination"],output));keys.update((arc["origin"],item) for item,b in recipe)
    for g in net["groups"]:
        keys.add((g["orders"][0]["node"],g["id"]))
        first = g["orders"][0]
        check(all((o["node"],o["due"],o["bom"],o["weight"]) == (first["node"],first["due"],first["bom"],first["weight"]) for o in g["orders"]),"ORDER_GROUP_EQUIVALENCE",g["id"])
        assembly=next((a for a in arcs if a["origin"] == OEM and a["destination"] == first["node"]),None)
        check(assembly is not None and assembly["recipes"].get(g["id"]) == first["bom"],"ORDER_ASSEMBLY_BOM_IDENTITY",g["id"])
    vins=[o["vin"] for g in net["groups"] for o in g["orders"]]
    check(len(vins) == len(set(vins)),"DUPLICATE_VIN_ORDER")
    z = get("Z")
    total_demand = sum(len(g["orders"])*g["orders"][0]["weight"] for g in net["groups"])
    check(z <= total_demand,"SERVICE_EPIGRAPH_BOUND","Z",total_demand,z)
    services = {}
    for profile in context["profiles"]:
        name = profile["name"]
        if any(len(profile[k]) != len(periods) for k in ("release","production","transport")):
            raise CertificationError([dict(code="RISK_VECTOR_DIMENSION",scenario=name)])
        check(all(0 <= F(v) <= 1 for k in ("release","production","transport") for v in profile[k]),"RISK_FACTOR_DOMAIN",scenario=name)
        check(tuple(profile["periods"]) == periods,"RISK_TIME_IDENTITY",scenario=name)
        check(all(F(a) <= F(b) for a,b in zip(profile["release"],profile["release"][1:])),"L1_CUMULATIVE_TRAJECTORY",scenario=name)
        pre = "post|"+name+"|"
        postget = lambda kind,*index:get(pre+kind+"|"+"|".join(map(str,index)))
        changes = {}
        def change(key,q):
            changes[key] = changes.get(key,0)+q
        last_release = 0
        for j,t in enumerate(periods):
            release = math.floor(F(profile["release"][j])*x[0])
            actual = postget("K",t)
            check(actual == release,"L1_CUMULATIVE_FLOOR",pre+"K|"+str(t),release,actual,period=t,scenario=name)
            for item,b in zip(COMPONENTS,BOM):
                change((PROD,item,t),b*(release-last_release))
            last_release = release
        for arc in arcs:
            origin,dest = arc["origin"],arc["destination"]
            for j,t in enumerate(periods):
                total = 0
                for output,recipe in arc["recipes"].items():
                    q = postget("q",origin,dest,output,t);total += q
                    limit = sku_caps.get((origin,dest,output,t))
                    check(limit is None or q <= limit,"POST_SKU_CAP",output,limit,q,period=t,scenario=name)
                    for item,b in recipe:
                        change((origin,item,t),-b*q)
                    arrival = t+arc["lead"]
                    if arrival in periods:
                        change((dest,output,arrival),q)
                multiplier = F(profile["production"][j]) if (origin,dest) == (PROD,T1) else F(profile["transport"][j]) if (origin,dest) == (T1,OEM) else F(1)
                check(0 <= multiplier <= 1,"RISK_FACTOR_DOMAIN",actual=multiplier,scenario=name,period=t)
                cap = F(arc["capacity"].get(t,arc["capacity"].get(str(t))))*multiplier
                check(total <= cap,"POST_RISK_CAPACITY",origin+"→"+dest,cap,total,period=t,scenario=name)
                limit = group_caps.get((origin,dest,t))
                check(limit is None or total <= limit,"POST_GROUP_CAP",origin+"→"+dest,limit,total,period=t,scenario=name)
        service = 0
        for g in net["groups"]:
            first = g["orders"][0]
            total = 0
            for t in periods:
                q = postget("y",g["id"],t);total += q
                change((first["node"],g["id"],t),-q)
                if t <= first["due"]:
                    service += first["weight"]*q
            check(total <= len(g["orders"]),"ORDER_TOTAL_BOUND",g["id"],len(g["orders"]),total,scenario=name)
        for node,item in sorted(keys):
            # Ordinary nonbattery stock and NEW protection have distinct sources.
            last = initial.get((node,item),0)+(x[1] if (node,item) == (T1,PACK) else x[2] if (node,item) == (OEM,PACK) else 0)
            for j,t in enumerate(periods):
                extra = postget("in",node,item,t) if (node,item) in external else 0
                expected = last+background.get((node,item,t),0)+extra+changes.get((node,item,t),0)
                actual = postget("I",node,item,t)
                check(actual == expected,"POST_MATERIAL_BALANCE",pre+f"I|{node}|{item}|{t}",expected,actual,period=t,scenario=name,node=node,item=item)
                lo,hi = bounds.get((node,item),(0,None))
                check(actual >= lo and (hi is None or actual <= hi),"POST_STOCK_BOUND",item,(lo,hi),actual,period=t,scenario=name,node=node)
                if node == PROD and item in COMPONENTS and hi is not None:
                    b = BOM[COMPONENTS.index(item)]
                    locked = b*(x[0]-math.floor(F(profile["release"][j])*x[0]))
                    check(actual+locked <= hi,"LOCKED_PLUS_AVAILABLE_STOCK",item,hi,actual+locked,period=t,scenario=name)
                last = actual
        check(service >= z,"SCENARIO_SERVICE_GUARANTEE","Z",">="+str(z),service,scenario=name)
        services[name] = service
    check(len(services) == len(context["profiles"]),"DUPLICATE_RISK_IDENTITY")
    extras = set(values)-seen
    check(not extras,"UNEXPECTED_OR_SCENARIO_INDEXED_PREPARATION",actual=sorted(extras)[:10])
    if violations:
        raise CertificationError(violations)
    return dict(policy=x,exact_cost=str(expense),cost_ledger={k:str(v) for k,v in ledger.items()},
        exposure=exposure,feasible_service_by_risk=services,worst_feasible_service=min(services.values()),
        epigraph=z,checked_columns=len(seen),independent_material_time_cost_pass=True,
        certification_scope="FEASIBLE_WITNESS_NOT_AN_INDEPENDENT_GLOBAL_OPTIMALITY_PROOF")


def certify_optimum(snapshot,objective,values,tolerance=F("1/10000000")):
    """OPTIMAL + exact primal + solver-bound exclusion on a proved lattice.

    A native bound is a numerical MILP solver certificate, not a newly proved
    rational dual certificate. No TIME_LIMIT result passes this policy.
    """
    if snapshot.get("status") != "OPTIMAL" or snapshot.get("solution_count",0) < 1 or snapshot.get("gap") != 0:
        raise CertificationError([dict(code="UNCERTIFIED_STATUS_OR_GAP",actual=snapshot.get("status"))])
    coeff = list(objective["terms"].values())
    if any(type(c) is not int for c in coeff) or type(objective["constant"]) is not int:
        raise CertificationError([dict(code="UNPROVED_INTEGER_OBJECTIVE_LATTICE")])
    value = objective["constant"]+sum(c*values[k] for k,c in objective["terms"].items())
    if abs(value) > 2**53-1:
        raise CertificationError([dict(code="OBJECTIVE_OUTSIDE_EXACT_DOUBLE_INTEGER_DOMAIN")])
    gap = reduce(math.gcd,(abs(c) for c in coeff),0)
    try:
        reported,bound = (F(str(snapshot[k])) for k in ("objective_value","objective_bound"))
    except (ValueError,KeyError,TypeError):
        raise CertificationError([dict(code="MISSING_OR_NONFINITE_BOUND")])
    valid = abs(reported-value) <= tolerance and abs(bound-value) <= tolerance
    if gap:
        valid = valid and (bound+tolerance < value+gap if objective["sense"] == "max" else bound-tolerance > value-gap)
    else:
        valid = valid and reported == bound == value
    if not valid:
        raise CertificationError([dict(code="BOUND_OR_OBJECTIVE_LATTICE_FAILED",expected=value,actual=str(bound))])
    return dict(exact_scaled_value=value,scale=objective["scale"],lattice_spacing=gap,
        unscaled_value=str(F(value,objective["scale"])),bound=str(bound),objective=str(reported),
        certificate="NATIVE_OPTIMAL_BOUND_ON_PROVED_INTEGER_LATTICE_PLUS_EXACT_PRIMAL",
        rational_dual_certificate_produced=False)

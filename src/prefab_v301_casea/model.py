"""Case A only. Same Direct variables, event order and objectives."""
from dataclasses import replace
from prefab_v301.direct_preflight import semantic_hash
from fractions import Fraction

from prefab_v301.adapter import compile_instance, load_candidate, require
from prefab_v301.direct_input import Input, START
from prefab_v301.direct_milp import Direct
from prefab_v301.verification import zero_order, replay


def panel(size, budget=None):
    i = compile_instance(load_candidate("A"), "BASE", "unrestricted")
    last = {"Small": 0, "Medium": 6, "Full": 13}[size]
    orders = {k:o for k,o in i.orders.items() if o.due <= last}
    states = i.states - {o.shipment for o in i.orders.values() if o.id not in orders}
    i = replace(i, orders=orders, states=states,
                state_caps={s:i.state_caps[s] for s in states},
                activities={k:a for k,a in i.activities.items() if a.order_id is None or a.order_id in orders},
                finished_states={o.shipment:i.finished_states[o.shipment] for o in orders.values()},
                budget=i.budget if budget is None else Fraction(budget))
    return Input(i, START, frozenset(r for a in i.activities.values()
                                    if a.kind=="purchase" for r,_ in a.uses), {}, {})


def redundant_assembly(i):
    require(i.case=="A", "Case A only")
    final = {o.assembly for o in i.orders.values()}
    # No instantaneous producer can follow a consumer of that state.
    emitted = set()
    for aid in reversed(zero_order(i)):
        a = i.activities[aid]
        if aid in final:
            require(not emitted.intersection(dict(a.inputs)), "later replenishment")
        emitted.update(dict(a.outputs))
    for a in i.activities.values():
        if a.id in final:
            require(a.lead==0 and a.uses==(("zp7->zp8",1),) and
                    a.outputs==((i.orders[a.order_id].shipment,1),) and
                    a.outputs[0][0][0]=="zp8" and all(s[0]=="zp7" for s,_ in a.inputs),
                    "assembly signature")
        else:
            require(all(s[0]!="zp8" for s,_ in a.inputs+a.outputs), "external finished activity")
    require(not any(l.state[0]=="zp8" for l in i.opening_lots+i.history)
            and all(s[0]!="zp8" for s in i.terminal.allowed), "finished inflow")
    bound = max(sum(s.post_caps["zp7->zp8"]) for s in i.scenarios.values())
    require(bound <= min(i.node_caps["zp8"], *(i.state_caps[o.shipment] for o in i.orders.values())),
            "finished storage may bind")
    return final


class Compact(Direct):
    def __init__(self, data, env):
        self.final = redundant_assembly(data.inst)
        super().__init__(data, env)

    def omitted(self, key):
        return key[0] in ("instant","take","put") and key[3] in self.final

    def _row(self, key, expr):
        if not self.omitted(key):
            super()._row(key, expr)


def fixed_model(data, starts, scenario, env):
    """One scenario. Fix every PRE start, including implicit zeros."""
    i = data.inst
    replay(i, "PRE", starts, {})
    require(scenario in i.scenarios, "unknown scenario")
    single = replace(data, inst=replace(i, scenarios={scenario:i.scenarios[scenario]}))
    m = Compact(single, env)
    for k,v in m.v.items():
        if k[:2]==("x","PRE"):
            v.LB = v.UB = starts.get(k[2:],0)
    m.identity=semantic_hash([m.identity,policy_key(data,starts)])
    m.model.update()
    return m


def policy_key(data, starts):
    return semantic_hash([data.identity(),sorted((k,q) for k,q in starts.items() if q)])


def certificate_digest(c):
    return semantic_hash([c["policy"], c["scenario"], c["independent"], c["status"],
                          c["bound"], c["otd"], sorted(c["starts"].items()),
                          sorted(c["deliveries"].items()), c["raw_sha256"]])


def policy_scores(data, starts, certificates, accepted_digests):
    """Consume already independently verified certificates. Do not infer optimality from replay."""
    import hashlib
    i = data.inst
    require(set(certificates)==set(i.scenarios), "incomplete scenario set")
    pre = replay(i,"PRE",starts,{})
    scores = {}
    key = policy_key(data,starts)
    for w,c in certificates.items():
        require(c["policy"]==key and c["scenario"]==w and c["independent"] is True
                and c["status"]=="OPTIMAL" and c["bound"]==c["otd"]
                and c["raw_sha256"]==hashlib.sha256(c["evidence"]).hexdigest()
                and certificate_digest(c)==accepted_digests.get(w)
                and c["evidence"] and c["verified"] is True, "uncertified independent OTD")
        trace = replay(i,"POST",c["starts"],c["deliveries"],scenario=w,protection=pre.terminal)
        require(trace.on_time==c["otd"], "OTD replay")
        scores[w]=trace.on_time
    return scores


def gains(x0, xr):
    require(set(x0)==set(xr) and "NR" in x0 and len(x0)>1,"unpaired panels")
    def values(x):
        return x["NR"],min(x.values()),x["NR"]-min(x.values())
    a,b=values(x0),values(xr)
    result=dict(G_normal=b[0]-a[0],G_worst=b[1]-a[1])
    result.update(Q0_x0=a[0], QW_x0=a[1], L_x0=a[2], Q0_xR=b[0], QW_xR=b[1], L_xR=b[2])
    result["G_risk"]=a[2]-b[2]
    require(result["G_risk"]==result["G_worst"]-result["G_normal"],"identity")
    return result

"""Cumulative physical accounting from primitive synthetic data, not IR rows.

No prototype builder/replay/cost/DP functions are imported. State occupations
are closed-form event sums. This audits feasible witnesses, not dual bounds.
"""
from fractions import Fraction as F

CELL = ("componment_battery1", "componment_battery2", "componment_battery3")
PROD, T1, OEM, PACK = "battery-supplier_prod", "battery-supplier_inv", "zp7", "BEV"
STATES = ("C", "T", "O", "U", "WIP", "V")


def preparation(case, x, events, stored=None, static=False):
    spec, costs = case["preparation"], case["costs"]
    c, t, o = x
    n, p, f = c+t+o, t+o, o
    assert min(x) >= 0 and all(not q or a for q,a in zip(x,spec["allowed"]))
    if static:
        H = {k:stored.get("H_"+k,0) for k in STATES}
        if case["mode"] == "P2":
            assert (H["U"], H["WIP"], H["V"]) == (20*n,p,f)
        account = n+F(costs["alpha"])*p+F(costs["beta"])*f
        account += sum((F(row["rate"])*H[row["state"]] for row in costs["charges"]), F(0))
        assert account <= F(spec["budget"])
        return dict(policy=x, exposure=H, cost=account, static_timing_relaxation=True)
    assert n <= spec["supply"] and p <= spec["production"] and f <= spec["transport"]
    assert all(b*n <= limit for b,limit in zip((10,6,4),spec["components"]))
    u, pp, ff = events
    assert tuple(map(lambda m:sum(m.values()), events)) == (n,p,f)
    for mapping, lead in zip(events, (20,1,1)):
        assert all(-spec["window"] <= s < 0 and s+lead <= 0 and q >= 0 for s,q in mapping.items() if q)
    for mapping, rate in ((pp,spec["production_rate"]),(ff,spec["transport_rate"])):
        assert rate is None or all(q <= rate for q in mapping.values())
    H = dict.fromkeys(STATES,0)
    for s in range(-spec["window"],1):
        state = dict(
            C=sum(q for r,q in u.items() if r+20 <= s)-sum(q for r,q in pp.items() if r <= s),
            T=sum(q for r,q in pp.items() if r+1 <= s)-sum(q for r,q in ff.items() if r <= s),
            O=sum(q for r,q in ff.items() if r+1 <= s),
            U=sum(q for r,q in u.items() if r <= s < r+20),
            WIP=sum(q for r,q in pp.items() if r <= s < r+1),
            V=sum(q for r,q in ff.items() if r <= s < r+1))
        assert min(state.values()) >= 0, ("negative physical stock",s,state)
        if stored is not None and case["mode"] != "P0":
            for k in STATES:
                assert stored[f"pre|{k}|{s}"] == state[k], (k,s)
            for item,b in zip(CELL,(10,6,4)):
                assert stored[f"pre_component|{item}|{s}"] == b*state["C"]
        if s < 0:
            for k in STATES:
                H[k] += state[k]
    assert (state["C"],state["T"],state["O"]) == x
    assert state["U"] == state["WIP"] == state["V"] == 0
    assert (H["U"],H["WIP"],H["V"]) == (20*n,p,f)
    assert sum(H.values()) == sum(-s*q for s,q in u.items())
    if stored is not None and case["mode"] != "P0":
        assert all(stored["H_"+k] == H[k] for k in STATES)
    expense = F(n)+F(costs["alpha"])*p+F(costs["beta"])*f
    expense += sum((F(row["rate"])*H[row["state"]] for row in costs["charges"]),F(0))
    assert expense <= F(spec["budget"])
    return dict(policy=x, exposure=H, cost=expense, static_timing_relaxation=False)


def witness(case, values, original, static=False):
    assert set(values) == set(original["variables"])
    for key, value in values.items():
        assert isinstance(value,int) and value >= F(original["variables"][key]["lb"])
        ub = original["variables"][key]["ub"]
        assert ub is None or value <= F(ub)
    x = tuple(values["x_"+k] for k in ("C","T","O"))
    if case["mode"] == "P0" or static:
        c,t,o = x
        events = ({-20:c,-21:t,-22:o},{-1:t,-2:o},{-1:o})
    else:
        events = tuple({int(key.split("|")[2]):value for key,value in values.items()
                        if key.startswith("pre|"+kind+"|")} for kind in ("u","p","f"))
    account = preparation(case,x,events,values,static)
    micro = case["recourse"]
    horizon = len(micro["production_caps"])
    groups = {"G"+str(d):sum(v == d for v in micro["dues"]) for d in set(micro["dues"])}
    service_by_risk = {}
    for profile in case["profiles"]:
        pre = "post|"+profile["name"]+"|"
        get = lambda kind,*parts:values[pre+kind+"|"+"|".join(map(str,parts))]
        p = {s:get("q",PROD,T1,PACK,s) for s in range(1,horizon+1)}
        f = {s:get("q",T1,OEM,PACK,s) for s in range(1,horizon+1)}
        a = {(g,s):get("q",OEM,"zp8",g,s) for g in groups for s in range(1,horizon+1)}
        y = {(g,s):get("y",g,s) for g in groups for s in range(1,horizon+1)}
        for s in range(1,horizon+1):
            K = int(F(profile["release"][s-1])*x[0])
            assert get("K",s) == K
            assert p[s] <= F(profile["production"][s-1])*micro["production_caps"][s-1]
            assert f[s] <= F(profile["transport"][s-1])*micro["transport_caps"][s-1]
            assert sum(a[g,s] for g in groups) <= len(micro["dues"])
            c_remaining = K-sum(p[t] for t in p if t <= s)
            t_remaining = x[1]+sum(p[t] for t in p if t+1 <= s)-sum(f[t] for t in f if t <= s)
            o_remaining = x[2]+sum(f[t] for t in f if t+1 <= s)-sum(q for (g,t),q in a.items() if t <= s)
            assert min(c_remaining,t_remaining,o_remaining) >= 0
            for item,b in zip(CELL,(10,6,4)):
                assert get("I",PROD,item,s) == b*c_remaining
                assert get("I",PROD,item,s)+b*(x[0]-K) <= 1000
                assert get("q","battery-supplier_trans",PROD,item,s) == 0
            assert get("I",T1,PACK,s) == t_remaining
            assert get("I",OEM,PACK,s) == o_remaining
            for g,count in groups.items():
                stock = sum(a[g,t]-y[g,t] for t in range(1,s+1))
                assert stock >= 0 and get("I","zp8",g,s) == stock
                assert sum(y[g,t] for t in range(1,horizon+1)) <= count
        served = sum(q for (g,s),q in y.items() if s <= int(g[1:]))
        assert served >= values["Z"]
        service_by_risk[profile["name"]] = served
    assert not any(k.startswith("post|") and "|pre|" in k for k in values)
    return dict(policy=x, exact_cost=str(account["cost"]), exposure=account["exposure"],
                feasible_service_by_risk=service_by_risk,
                physical_checks_pass=True, integer_bound_checks_pass=True,
                risk_semantics_checks_pass=True, nonanticipativity_pass=True,
                source="PRIMITIVE_INPUT_CUMULATIVE_EVENT_ACCOUNTING_NOT_IR_ROWS")

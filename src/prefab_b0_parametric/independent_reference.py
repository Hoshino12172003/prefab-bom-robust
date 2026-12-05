"""Independent tiny-instance oracle from primitive data, not production helpers.

Preparation is enumerated as unit material paths, recourse as cumulative flows
and explicit order dates. No IR, replay, cost helper, model builder or SDK import.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations_with_replacement, product

TAG = "SYNTHETIC_VERIFICATION_ONLY"


def _post(case,profile,x,max_checks=300000):
    micro = case["recourse"]
    due = micro["dues"]
    h = len(micro["production_caps"])
    if profile["periods"] != list(range(1,h+1)) and tuple(profile["periods"]) != tuple(range(1,h+1)):
        raise ValueError("independent micro calendar only")
    prod = [int(F(a)*q) for a,q in zip(profile["production"],micro["production_caps"])]
    trans = [int(F(a)*q) for a,q in zip(profile["transport"],micro["transport_caps"])]
    release = [int(F(a)*x[0]) for a in profile["release"]]
    best = checks = 0
    # Production/transit counts are independent time-expanded flow combinations.
    for p in product(*(range(c+1) for c in prod)):
        cumulative_p = [sum(p[:i+1]) for i in range(h)]
        if any(q > k for q,k in zip(cumulative_p,release)):
            continue
        for f in product(*(range(c+1) for c in trans)):
            cumulative_f = [sum(f[:i+1]) for i in range(h)]
            if any(cumulative_f[i] > x[1]+(cumulative_p[i-1] if i else 0) for i in range(h)):
                continue
            available = [x[2]+(cumulative_f[i-1] if i else 0) for i in range(h)]
            for dates in product(*(range(d+1) for d in due)):
                checks += 1
                if checks > max_checks:
                    raise RuntimeError("independent recourse incomplete;no certificate")
                delivered = [sum(0 < d <= i+1 for d in dates) for i in range(h)]
                if all(q <= stock for q,stock in zip(delivered,available)):
                    best = max(best,sum(d > 0 for d in dates))
                    if best == len(due):
                        return best  # Attained the separately proved demand upper bound.
    return best


def _validate(case):
    spec,costs,micro = case["preparation"],case["costs"],case["recourse"]
    if case.get("scope") != TAG or spec["scope"] != TAG or micro["scope"] != TAG:
        raise ValueError("independent oracle is synthetic-only")
    if not spec["qualified_receipt_at_0"] or spec["window"] > 24 or spec["supply"] > 4 or len(micro["dues"]) > 4:
        raise ValueError("outside independent verification domain")
    if any(F(costs[k]) < 0 for k in ("alpha","beta")) or F(spec["budget"]) < 0:
        raise ValueError("nonnegative exact input required")
    h = len(micro["production_caps"])
    if not 1 <= h <= 4 or len(micro["transport_caps"]) != h or any(not 1 <= d <= h for d in micro["dues"]):
        raise ValueError("invalid micro horizon/dues")
    for profile in case["profiles"]:
        if profile["identity"] != TAG or any(len(profile[k]) != h for k in ("release","production","transport")):
            raise ValueError("profile identity/dimension")
        if any(not 0 <= F(a) <= 1 for k in ("release","production","transport") for a in profile[k]):
            raise ValueError("profile factor")
        if any(F(a) > F(b) for a,b in zip(profile["release"],profile["release"][1:])):
            raise ValueError("noncumulative L1")
    if not case["profiles"] or len({p["name"] for p in case["profiles"]}) != len(case["profiles"]):
        raise ValueError("unique nonempty risk set required")
    rates = {r["state"]:F(r["rate"]) for r in costs["charges"]}
    if case["mode"] == "P2":
        if len(costs["charges"]) != 6 or set(rates) != {"C","T","O","U","WIP","V"}:
            raise ValueError("six explicit charges")
    elif costs["charges"]:
        raise ValueError("base-control charges not allowed")
    if any(r < 0 for r in rates.values()):
        raise ValueError("negative charge")
    return spec,costs,rates


def reference(case,static_a=False,max_paths=300000):
    spec,costs,rates = _validate(case)
    B = F(spec["budget"])
    W = spec["window"]
    cap = min(spec["supply"],*(q//b for q,b in zip(spec["components"],(10,6,4))),int(B))
    records,post_cache,seen = {},{},set()
    paths = []
    if case["mode"] == "P0" and (spec["production_rate"] is not None or spec["transport_rate"] is not None):
        raise ValueError("P0 is not QR")
    if static_a:
        # Same cost account, but node exposures are relaxed nonnegative variables.
        candidates = ((x,dict(C=0,T=0,O=0,U=20*sum(x),WIP=x[1]+x[2],V=x[2]),None)
                      for x in product(range(int(B)+1),repeat=3) if sum(x) <= int(B))
    elif case["mode"] == "P0":
        def endpoints():
            for x in product(range(cap+1),repeat=3):
                c,t,o = x
                if (sum(x) > cap or t+o > spec["production"] or o > spec["transport"]
                        or sum(x) and W < 20 or t+o and W < 21 or o and W < 22):
                    continue
                u = tuple((s,q) for s,q in ((-22,o),(-21,t),(-20,c)) if q)
                p = tuple((s,q) for s,q in ((-2,o),(-1,t)) if q)
                f = ((-1,o),) if o else ()
                yield x,dict(C=0,T=0,O=0,U=20*sum(x),WIP=t+o,V=o),(u,p,f)
        candidates = endpoints()
    else:
        for u in range(-W,-19):
            a = u+20
            if spec["allowed"][0]:
                paths.append((0,u,None,None,( -a,0,0,20,0,0)))
            for p in range(a,0):
                if spec["allowed"][1]:
                    paths.append((1,u,p,None,(p-a,-p-1,0,20,1,0)))
                for f in range(p+1,0):
                    if spec["allowed"][2]:
                        paths.append((2,u,p,f,(p-a,f-p-1,-f-1,20,1,1)))
        def units():
            attempts = 0
            for n in range(cap+1):
                for selected in combinations_with_replacement(range(len(paths)),n):
                    attempts += 1
                    if attempts > max_paths:
                        raise RuntimeError("independent paths incomplete;no certificate")
                    units = [paths[i] for i in selected]
                    x = tuple(sum(row[0] == kind for row in units) for kind in range(3))
                    if x[1]+x[2] > spec["production"] or x[2] > spec["transport"]:
                        continue
                    events = [Counter(row[i] for row in units if row[i] is not None) for i in (1,2,3)]
                    if any(rate is not None and any(q > rate for q in mapping.values())
                           for rate,mapping in zip((None,spec["production_rate"],spec["transport_rate"]),events)):
                        continue
                    key = tuple(tuple(sorted(mapping.items())) for mapping in events)
                    if key in seen:
                        continue
                    seen.add(key)
                    exposure = dict(zip(("C","T","O","U","WIP","V"),
                                        (sum(row[4][i] for row in units) for i in range(6))))
                    yield x,exposure,key
        candidates = units()
    feasible = 0
    for x,exposure,events in candidates:
        if any(q and not allowed for q,allowed in zip(x,spec["allowed"])):
            continue
        expense = F(sum(x))+F(costs["alpha"])*(x[1]+x[2])+F(costs["beta"])*x[2]
        expense += sum((rates.get(k,F(0))*v for k,v in exposure.items()),F(0))
        if expense > B:
            continue
        feasible += 1
        if x not in post_cache:
            post_cache[x] = tuple(_post(case,p,x) for p in case["profiles"])
        if x not in records or expense < records[x]["cost"]:
            records[x] = dict(cost=expense,q=min(post_cache[x]),post_Q=post_cache[x],events=events,exposure=exposure)
    if not records:
        raise ValueError("empty independent preparation set")
    value = max(r["q"] for r in records.values())
    r0 = tuple(sorted(x for x,r in records.items() if r["q"] == value))
    expense = min(records[x]["cost"] for x in r0)
    r1 = tuple(x for x in r0 if records[x]["cost"] == expense)
    ranges = lambda policies:{key:(min(x[i] for x in policies),max(x[i] for x in policies)) for i,key in enumerate(("C","T","O"))}
    return dict(value=value,cost=expense,R0=r0,R1=r1,R0_ranges=ranges(r0),R1_ranges=ranges(r1),
                records=records,feasible_trajectories=feasible,method="UNIT_PATHS_AND_CUMULATIVE_POST_FLOWS_NOT_PRODUCTION_HELPERS")

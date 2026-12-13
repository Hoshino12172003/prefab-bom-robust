"""Independent replay from actions, plus exact evaluation of actual Gurobi rows."""
from collections import Counter, defaultdict
from dataclasses import replace
from fractions import Fraction
from hashlib import sha256
import json

from .adapter import require
from .verification import joint_objectives


def witness(data, prep, responses):
    i = data.inst
    # Check receipt quotas directly on a separate event ledger. The legacy replay
    # checks all non-clock constraints, including totals, at the original starts.
    loads = defaultdict(Counter)
    for w, plan in [("PRE", prep), *((k, row[0]) for k, row in responses.items())]:
        for (day, name), q in plan.items():
            a = i.activities[name]
            if a.kind == "purchase":
                for r, v in a.uses:
                    if r in data.procurement:
                        slot = day if data.clock == "START" else day+a.lead
                        loads[w, r][slot] += v*q
    for (w, r), slots in loads.items():
        if w == "PRE":
            cap = (i.pre_caps if data.clock == "START" else data.receipt_pre)[r]
            origin = i.pre_days[0]
        else:
            cap, origin = i.scenarios[w].post_caps[r], 0
        require(all(0 <= t-origin < len(cap) and q <= cap[t-origin] for t, q in slots.items()), "quota")
    for w in i.scenarios:
        for r, n in data.lifetime.items():
            require(loads["PRE", r].total()+loads[w, r].total() <= n, "lifetime")

    if data.clock == "RECEIPT":
        def relax(w, caps):
            return {r: (loads[w, r].total(),)*len(v) if r in data.procurement else v for r, v in caps.items()}
        i = replace(i, pre_caps=relax("PRE", i.pre_caps), scenarios={
            w: replace(s, post_caps=relax(w, s.post_caps)) for w, s in i.scenarios.items()})
    levels, traces = joint_objectives(i, prep, responses)
    x = {("z",): levels[0], ("b",): levels[1]}
    boundary = Counter()
    for w, (starts, deliveries) in [("PRE", (prep, {})), *responses.items()]:
        changes = defaultdict(Counter)
        stock = boundary.copy()
        if w != "PRE":
            for lot in (*i.opening_lots, *i.history):
                changes[lot.day][lot.state] += lot.quantity
        for (t, name), n in starts.items():
            a = i.activities[name]
            x["x", w, t, name] = n
            for s, u in a.inputs:
                changes[t][s] -= n*u
            for s, u in a.outputs:
                changes[t+a.lead][s] += n*u
        for (t, oid), n in deliveries.items():
            x["y", w, t, oid] = n
            changes[t][i.orders[oid].shipment] -= n
        for t in (*i.pre_days, 0) if w == "PRE" else i.post_days:
            stock.update(changes[t])
            for s in i.states:
                x["I", w, t, s] = stock[s]
            if w != "PRE":
                for o in i.orders.values():
                    if t >= o.release:
                        x["U", w, t, o.id] = o.quantity-sum(
                            n for (d, oid), n in deliveries.items() if oid == o.id and d <= t)
        if w == "PRE":
            boundary = stock
    return x, levels, traces


def vector(d, sparse):
    require(sparse.keys() <= d.v.keys(), "foreign variable")
    return [sparse.get(k, 0) for k in d.v]


def exact(n):
    require(n.is_integer() and abs(n) < 2**53, "non-integer or unsafe matrix entry")
    return int(n)


def matrix(d):
    m = d.model
    m.update()
    vs, rows = m.getVars(), m.getConstrs()
    require(len(vs) == len(d.v) and len(rows) == len(d.rows)
            and all(a.sameAs(b) for a, b in zip(vs, d.v.values()))
            and all(a.sameAs(b) for a, b in zip(rows, d.rows.values())), "index drift")
    columns = [(k, exact(v.UB), exact(v.Obj)) for k, v in d.v.items()]
    require(all(v.VType == "I" and v.LB == 0 and v.UB >= 0 for v in vs), "domain")
    require(m.ModelSense == (-1 if not d.locks else 1) and m.ObjCon == 0, "objective")
    equations, seen, used, duplicates = [], set(), set(), []
    for key, row in d.rows.items():
        expr = m.getRow(row)
        terms = tuple(sorted((expr.getVar(j).index, exact(expr.getCoeff(j))) for j in range(expr.size())))
        used.update(j for j, c in terms if c)
        item = (row.Sense, exact(row.RHS), terms)
        if item in seen:
            duplicates.append(key)
        seen.add(item)
        equations.append((key, *item))
    require(len(used) == len(vs), "orphan variable")
    identity = sha256(json.dumps([m.ModelSense, columns, equations], separators=(",", ":")).encode()).hexdigest()
    return columns, equations, duplicates, identity


def residuals(snapshot, values):
    columns, equations, _, _ = snapshot
    require(len(values) == len(columns), "vector dimension")
    bad = []
    for (key, ub, _), n in zip(columns, values):
        if type(n) is not int or not 0 <= n <= ub:
            bad.append(key)
    for key, sense, rhs, terms in equations:
        delta = sum(values[j]*v for j, v in terms)-rhs
        if {"=": delta != 0, "<": delta > 0, ">": delta < 0}[sense]:
            bad.append(key)
    return bad


def check(d, snap, values, levels):
    bad = residuals(snap, values)
    require(not bad, f"rows or bounds: {bad[:3]}")
    require(tuple(levels[:len(d.locks)]) == d.locks, "prior optimum changed")
    value = sum(v*c for v, (_, _, c) in zip(values, snap[0]))
    scale = d.scale if len(d.locks) == 2 else 1
    require(Fraction(value, scale) == levels[len(d.locks)], "objective mismatch")
    return value

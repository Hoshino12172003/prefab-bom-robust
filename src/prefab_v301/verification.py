"""Read-only structural audits and feasibility replay of supplied schedules."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from graphlib import CycleError, TopologicalSorter
from itertools import combinations
from typing import Mapping

from .adapter import Candidate, Instance, InputError, State, count, fingerprint, money, require
from .formula import backlog_at_close

Starts = Mapping[tuple[int, str], int]
Deliveries = Mapping[tuple[int, str], int]


def _order(graph, name):
    try:
        return tuple(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise InputError(f"{name}: cycle {exc.args[1]}") from exc


def zero_order(inst: Instance) -> tuple[str, ...]:
    outputs = defaultdict(set)
    for a in inst.activities.values():
        if a.lead == 0:
            for x, _ in a.outputs:
                outputs[x].add(a.id)
    graph = {a.id: {producer for x, _ in a.inputs for producer in outputs[x]}
             for a in inst.activities.values() if a.lead == 0}
    return _order(graph, "zero-lead activities")


def validate_bto_bindings(inst: Instance) -> None:
    """Check ownership, recipe, and the single producer/consumer inventory ledger."""
    finished = inst.finished_states
    require(set(finished) == {o.shipment for o in inst.orders.values()} <= inst.states,
            "finished state declarations differ from order bindings")
    require(inst.terminal.allowed.isdisjoint(finished), "finished BTO stock cannot enter PRE protection")
    pool_recipes = {}
    for oid, order in inst.orders.items():
        binding = finished[order.shipment]
        assembly = inst.activities.get(order.assembly)
        recipe = tuple(sorted(order.required_inputs))
        require(oid == order.id and binding.product_config == order.product_config
                and binding.owner_order in (None, oid), f"{oid}: incompatible finished state ownership or configuration")
        require(assembly is not None and assembly.id == order.assembly and assembly.kind == "assembly"
                and assembly.order_id == oid and assembly.pre_cost is None
                and assembly.outputs == ((order.shipment, 1),) and recipe
                and tuple(sorted(assembly.inputs)) == recipe, f"{oid}: incompatible BTO assembly or direct BOM")
        if binding.owner_order is None:
            require(pool_recipes.setdefault(order.shipment, recipe) == recipe,
                    f"{oid}: shared finished state has inconsistent BOM")
    for aid, a in inst.activities.items():
        if a.order_id is not None:
            require(a.order_id in inst.orders and inst.orders[a.order_id].assembly == aid,
                    f"{aid}: unbound or duplicate BTO producer")
        else:
            require(finished.keys().isdisjoint(x for x, _ in a.outputs), "alternative BTO source is not enabled")
        require(finished.keys().isdisjoint(x for x, _ in a.inputs), "BTO stock cannot be reused as a raw input")
    require(all(lot.state not in finished or lot.quantity == 0 for lot in (*inst.opening_lots, *inst.history)),
            "invalid stock provenance: BTO finished stock must result from assembly")


def validate_instance(inst: Instance) -> None:
    require(inst.case in ("A", "B") and bool(inst.nodes) and bool(inst.orders), "case domain invalid")
    require(set(inst.pre_caps) <= set(inst.post_nominal_caps) == set(inst.resource_units),
            "resource definitions and units differ")
    require(all(isinstance(s, str) and s.strip() for s in inst.resource_units.values()), "resource unit missing")
    require(set(inst.state_caps) == set(inst.states) and set(inst.node_caps) == set(inst.nodes), "storage cap index differs")
    for state, q in inst.state_caps.items():
        require(state[0] in inst.nodes, "stock state at an unknown node")
        count(q, "state cap")
    for q in inst.node_caps.values():
        count(q, "node cap")
    require(inst.terminal.allowed <= inst.states, "unknown terminal state")
    require(inst.terminal.shared.isdisjoint(inst.terminal.modules), "shared and module state overlap")
    require(set(inst.pre_totals) <= set(inst.pre_caps) and set(inst.post_totals) <= set(inst.post_nominal_caps),
            "total capacity assigned to unknown resource")
    for row in (*inst.pre_totals.values(), *inst.post_totals.values()):
        count(row, "total cap")
    validate_bto_bindings(inst)
    owners = set()
    for o in inst.orders.values():
        require(0 <= o.release <= o.due < len(inst.post_days) - 1, "release/due/tail order check failed")
        count(o.quantity, "demand", 1)
        require(len(set(o.members)) == len(o.members) and owners.isdisjoint(o.members), "duplicate order member")
        if inst.case == "A":
            require(len(o.members) == o.quantity, "VIN count does not match demand")
        owners.update(o.members)
    for a in inst.activities.values():
        count(a.lead, "lead")
        require(bool(a.outputs) and bool(a.uses), "activity lacks output or resource")
        for rows in (a.inputs, a.outputs):
            require(len(dict(rows)) == len(rows) and set(dict(rows)) <= inst.states,
                    f"{a.id}: duplicate or unqualified state")
            for _, q in rows:
                count(q, f"{a.id} BOM coefficient", 1)
        require(len(dict(a.uses)) == len(a.uses) and set(dict(a.uses)) <= set(inst.post_nominal_caps),
                "duplicate or unknown activity resource")
        for _, q in a.uses:
            count(q, "capacity coefficient", 1)
        require((not a.inputs) == (a.kind == "purchase"), f"{a.id}: invalid source of new stock")
        if a.kind == "transport":
            failure = f"{a.id}: transport changes material or duplicates stock"
            require(len(a.inputs) == len(a.outputs) == 1, failure)
            ((origin, input_sku), q), ((dest, output_sku), delivered) = a.inputs[0], a.outputs[0]
            require(origin != dest and input_sku == output_sku and q == delivered, failure)
        if a.pre_cost is not None:
            require(a.pre_cost > 0 and set(dict(a.uses)) <= set(inst.pre_caps), "PRE activity capacity or fee missing")
            require(set(dict(a.inputs + a.outputs)) <= set(inst.holding), "PRE holding valuation missing")
    lot_ids = set()
    for lots, src in ((inst.opening_lots, "opening"), (inst.history, "history")):
        for lot in lots:
            require(lot.id not in lot_ids and lot.state in inst.states
                    and lot.source == src and lot.day >= 0, "lot overlap or invalid stock provenance")
            require(src != "opening" or lot.day == 0, "opening lot is not at the reveal boundary")
            count(lot.quantity, "lot quantity")
            lot_ids.add(lot.id)
    require(inst.plan_mode in {"NONE", "UPPER", "FIXED"}
            and (bool(inst.plan) == (inst.plan_mode != "NONE")), "invalid normal plan interpretation")
    for row in inst.plan:
        require(row.day in inst.post_days and bool(row.activities) and set(row.activities) <= inst.activities.keys(),
                f"invalid normal plan row: {row.source}")
        count(row.quantity, "normal plan quantity")
    zero_order(inst)


def audit_risk(candidate: Candidate) -> int:
    """Reconstruct all catalog rows including aliases and clipped time horizons."""
    tested = 0
    modes = ({"MAIN": {"MED", "HIGH"}, "FULL_ONLY": {"FULL"}} if candidate.case == "A" else {
        "MAIN": {"BUY", "PROC", "TO"}, "COMMON": {"ASSEMBLY"}, "SUPPLY_ONLY": {"BUY"},
        "PROCESS_ONLY": {"PROC"}, "TRANSPORT_ONLY": {"TO"}, "JOINT_SP": {"BUY", "PROC"}, "JOINT_PD": {"PROC", "TO"},
    })
    for catalog in candidate.data["risk_catalogs"].values():
        nom = catalog["nominal_capacity_by_resource"]
        events = {x["event_id"]: x for x in catalog["events"]}
        require(len(events) == len(catalog["events"]), "duplicate event ID")
        for e in events.values():
            base = nom[e["resource"]]
            H = len(base)
            t0 = count(e["onset"], "onset")
            d, r = count(e["duration"], "duration", 1), count(e["recovery_days"], "recovery")
            a = money(e["availability"])
            require(t0 < H and a <= 1 and e["nominal_capacity_by_day"] == base, "invalid event domain")
            full = t0 + d + r
            expected = []
            for day in range(H):
                if t0 <= day < t0 + d:
                    expected.append(a)
                elif t0 + d <= day < full:
                    expected.append(a + (1 - a) * Fraction(day - (t0 + d) + 1, r + 1))
                else:
                    expected.append(Fraction(1))
            require(expected == [Fraction(n, q) for n, q in e["availability_ratio_exact_by_day"]],
                    f"{e['event_id']}: recovery interpolation mismatch")
            require([int(x * f) for x, f in zip(base, expected)] == e["effective_capacity_by_day"],
                    f"{e['event_id']}: effective capacity mismatch")
        canonical = {}
        compatibility = set()
        for row in catalog["scenarios"]:
            evs = tuple(row["events"])
            require(len(evs) <= 2 and evs not in compatibility, "invalid event budget or duplicate combination")
            compatibility.add(evs)
            override = {events[e]["resource"]: events[e]["effective_capacity_by_day"] for e in evs}
            require(len(override) == len(evs), "simultaneous alternatives for same resource")
            changed = {key: path for key, path in override.items() if path != nom[key]}
            rhs = fingerprint({**nom, **changed})
            require(changed == row["effective_capacity_override"] and rhs == row["effective_sha256"]
                    and canonical.setdefault(rhs, row["scenario_id"]) == row["effective_id"],
                    f"{row['scenario_id']}: alias or RHS mismatch")
            tested += 1
        require(len(set(canonical.values())) == len(canonical), "canonical scenarios are not unique")
        admissible = {(), *((key,) for key in events),
                      *(tuple(sorted(pair)) for pair in combinations(events, 2)
                        if events[pair[0]]["resource"] != events[pair[1]]["resource"])}
        require(compatibility == admissible, "catalog omitted a compatible event combination")
        require(catalog["panels"].keys() == modes.keys(), "unrecognized risk panel definition")
        for panel, levels in modes.items():
            for gamma in range(3):
                selected = [r for r in catalog["scenarios"] if len(r["events"]) <= gamma
                            and all(events[e]["level"] in levels for e in r["events"])]
                data = catalog["panels"][panel][str(gamma)]
                require(data["nominal_entries"] == len(selected)
                        and data["effective_ids"] == list(dict.fromkeys(x["effective_id"] for x in selected)),
                        f"{panel}/{gamma}: event eligibility or effective scenario mismatch")
    return tested


def equivalent_experiment_groups(candidate: Candidate) -> tuple[tuple[str, ...], ...]:
    """Report numerically equal frozen settings while retaining every experiment ID."""
    groups = defaultdict(list)
    for row in candidate.data["experiments"]:
        settings = sorted(row["settings"].items())
        key = tuple((k, tuple(v) if isinstance(v, list) else v) for k, v in settings)
        groups[key].append(row["experiment_id"])
    return tuple(tuple(group) for group in groups.values() if len(group) > 1)


def audit_case_a(candidate: Candidate) -> dict:
    """Read the embedded raw tables independently of the compiled policy objects."""
    require(candidate.case == "A", "Case A audit on different data")
    d = candidate.data
    raw, net = d["raw_source"], d["compiled_network"]
    products = {sku: group for _, sku, group, _ in raw["products"]["rows"]}
    arcs = {f"{a}->{b}": (a, b, lead, group) for _, a, b, lead, group in raw["arcs"]["rows"]}
    bom = defaultdict(dict)
    identity = set()
    for _, p, i, q in raw["BOM"]["rows"]:
        require(p in products and i in products, "BOM unknown product")
        count(q, "raw BOM", 1)
        if p == i:
            require(q == 1 and p not in identity, "invalid source self-convention")
            identity.add(p)
        else:
            require(i not in bom[p], "duplicate direct BOM edge")
            bom[p][i] = q
    _order(bom, "original BOM")
    require(len(identity) == 49, "unexpected self convention count")
    require(all((a["origin"], a["destination"], a["lead"], a["product_group"]) == arcs[r]
                for r, a in net["arcs"].items()) and set(net["arcs"]) == set(arcs), "original arc mismatch")
    for recipe in net["nonfinal_integer_activities"]:
        arc = recipe["resource"]
        orig, dst, lead, group = arcs[arc]
        out_n, sku, qty = recipe["positive_output"]
        require(out_n == dst and lead == recipe["lead"] and qty == 1 and products[sku] == group, "recipe output or lead")
        operation = {g_in: out for _, node, g_in, g_out, _, out, _, allowed in raw["operations"]["rows"]
                     if node == orig and g_out == group and allowed == 1}
        if group in operation:
            expected = {sku: 1}
        else:
            require(bool(operation) and all(q > 0 for q in operation.values()), "no eligible original conversion")
            relevant = {i: q for i, q in bom[sku].items() if products[i] in operation}
            require(all(q % operation[products[i]] == 0 for i, q in relevant.items()), "fractional compiled recipe")
            expected = {i: q // operation[products[i]] for i, q in relevant.items()}
        require(expected == {i: q for n, i, q in recipe["negative_inputs"] if n == orig}
                and len(expected) == len(recipe["negative_inputs"]), f"{sku}: direct BOM consumption mismatch")
    roots = {(n, p) for _, n, p in raw["nodes_inflow"]["rows"]}
    require(roots == {(a["outputs"][0][0], a["outputs"][0][1]) for a in net["procurement_activities"]},
            "purchase ignores original source eligibility")
    require(d["original_order_release"]["value"] is None and len(d["unknown_to_override"]) == 17,
            "enterprise NULL not preserved")
    reg = {r["parameter_id"]: r for r in candidate.parameter_registry}
    for name, override in d["unknown_to_override"].items():
        orig = reg["A.U." + name]
        require(orig["raw_value"] is orig["value"] is None and orig["status"] == "UNRESOLVED"
                and reg[override]["value"] is not None, "invalid enterprise overlay")
    source = {i: (n, v, q, day) for i, n, v, q, day in raw["demands"]["rows"]}
    demand = {v: (n, q, day - 61) for n, v, q, day in source.values()}
    require(len(source) == len(demand) == 28000, "source VIN duplication")
    require(not any(p in demand for table, col in {"max_flow_product_per_arc": 3, "initial_flows": 3,
                "initial_inventories": 2, "nodes_inflow": 2, "BOM": 2}.items()
                for row in raw[table]["rows"] for p in (row[col],))
            and all(size == 0 for _, p, _, size in raw["products"]["rows"] if p in demand),
            "new VIN-specific terms invalidate grouping")
    group_counts = {}
    for rule, rows in d["order_group_overlays"].items():
        covered = set()
        keys = set()
        lead = None if rule == "R0" else int(rule.removeprefix("R1_L"))
        for o in rows:
            due = o["due_day"]
            release = 0 if lead is None else max(0, due - lead)
            group_key = (o["destination"], due, release, tuple(sorted(o["bom"].items())), o["vehicle_weight"],
                         o["qualification"], o["plan_attribute"])
            vins = o["vin_ids"]
            require(o["release_day"] == release and len(set(vins)) == o["demand"] == len(vins)
                    and group_key not in keys and covered.isdisjoint(vins), "order grouping loses identity or attributes")
            require(all(demand[v] == (o["destination"], 1, due) and bom[v] == o["bom"] for v in vins),
                    "group deviates from original VIN, commitment or direct BOM")
            keys.add(group_key)
            covered.update(vins)
        require(covered == demand.keys() and len(rows) == 1286, "group coverage mismatch")
        group_counts[rule] = (len(rows), sum(g["demand"] for g in rows if g["release_day"] == 0))
    require(set(group_counts) == {"R0", "R1_L1", "R1_L2", "R1_L4", "R1_L7"}, "unexpected release rule coverage")
    fifo = {i: (a, b, p, t, q) for i, a, b, p, t, q in raw["initial_flows"]["rows"]}
    history = d["historical_inbound"]["data"]
    require(len({x[0] for x in history}) == len(fifo) == len(history) == 117, "history duplication")
    for i, key, sku, dispatch, start, eta, arrival, q in history:
        a, b, lead, _ = arcs[key]
        require((a, b, sku, dispatch, q) == fifo[i] and start == dispatch - 61 and eta == dispatch + lead
                and arrival == eta - 61 >= 0 and dispatch <= 60, "pipeline identity or time mismatch")
    initial = {i: (n, p, q, t) for i, n, p, q, _, _, t in raw["initial_inventories"]["rows"]}
    lots = d["initial_state_storage_and_plan"]["normal_stock_lots"]
    require({x["batch_id"]: (x["node"], x["item"], x["quantity"], x["source_day"]) for x in lots}
            == {f"XLSB:initial_inventories:{i}": key for i, key in initial.items()} and len(lots) == len(initial) == 82,
            "opening lot identity mismatch")
    cap = {(f"{a}->{b}", t): q for _, a, b, t, q in raw["capacity_at_arc"]["rows"]}
    require(len(cap) == 154 and len(arcs) == 11, "nominal capacity rows mismatch")
    buy = net["external_purchase_proxy_link_by_node"]
    for e in d["experiments"]:
        s = e["settings"]
        for res, values in e["pre_capacity_by_resource"].items():
            kind, key = ("supply", buy[res.split("@")[1]]) if res.startswith("BUY@") else (net["arcs"][res]["kind"], res)
            rate = money(s["alpha_" + kind])
            require(rate <= 1 and values == [int(rate * cap[key, 61 + ((t + s["calendar_phase"]) % 14)])
                                            for t in e["pre_days"]], f"{res}: dedicated PRE quota differs from dated source proxy")
    for cat in d["risk_catalogs"].values():
        for res, values in cat["nominal_capacity_by_resource"].items():
            key = buy[res.split("@")[1]] if res.startswith("BUY@") else res
            require(values == [cap[key, 61 + (t % 14)] for t in range(len(values))], f"{res}: POST nominal date projection differs")
    return group_counts


def audit_case_b(candidate: Candidate) -> None:
    """Check the independent two-product witness network against its direct recipes."""
    require(candidate.case == "B", "Case B audit on different data")
    d = candidate.data
    activities = {a["id"]: a for a in d["compiled_network"]["activity_rows"]}
    expected = {
        "BUY_G": ([], [["U", "G", 1]], {"BUY": 1}, 1),
        "SHIP_G": ([["U", "G", 1]], [["T", "G", 1]], {"UT": 1}, 1),
    }
    for v in ("A", "B"):
        m = f"M_{v}"
        expected[f"MAKE_{v}"] = ([["T", "G", 1]], [["T", m, 1]], {"PROC": 1}, 1)
        expected[f"SHIP_{v}"] = ([["T", m, 1]], [["O", m, 1]], {"TO": 1}, 1)
        expected[f"ASSEMBLE_{v}"] = ([["O", m, 1], ["O", f"H_{v}", 1]], [["O", f"P_{v}", 1]],
                                      {"ASSEMBLY": 1, f"ASM_{v}": 1}, 0)
    require(len(d["compiled_network"]["activity_rows"]) == len(expected) and activities.keys() == expected.keys(),
            "unexpected Case B activity domain")
    for id, (ins, outs, uses, lead) in expected.items():
        a = activities[id]
        require((sorted(a["inputs"]), a["outputs"], a["usage"], a["lead"]) == (sorted(ins), outs, uses, lead),
                f"{id}: independently specified BOM, lead or resource mismatch")
    for e in d["experiments"]:
        settings = e["settings"]
        post = d["risk_catalogs"][e["risk_catalog_id"]]["nominal_capacity_by_resource"]
        pre = {"BUY": "pre_buy_daily", "PROC": "pre_process", "UT": "pre_transport_ut", "TO": "pre_transport_to"}
        response = {"BUY": "post_buy_daily", "PROC": "post_process", "UT": "post_transport_ut", "TO": "post_transport_to",
                    "ASSEMBLY": "post_assembly", "ASM_A": "post_assembly_each", "ASM_B": "post_assembly_each"}
        require(e["pre_capacity_by_resource"] == {k: [settings[key]] * settings["W"] for k, key in pre.items()}
                and post == {k: [settings[key]] * settings["eval_H"] for k, key in response.items()},
                "Case B daily capacity settings differ from materialized rows")
        rule = settings["release"]
        due = settings["due"]
        release = 0 if rule == "R0" else max(0, due - int(rule.removeprefix("R1_L")))
        require([(x["quantity"], x["due"], x["release"], x["shipment_state"]) for x in e["orders"]]
                == [(q, due, release, ["O", f"P_{part}"]) for q, part in zip(settings["demand"], ("A", "B"))],
                "Case B order overlays differ from declared inputs")


def _load_bounds(inst: Instance, phase, usages, scenario, starts):
    caps = inst.pre_caps if phase == "PRE" else inst.scenarios[scenario].post_caps
    totals = inst.pre_totals if phase == "PRE" else inst.post_totals
    origin = inst.pre_days[0] if phase == "PRE" else 0
    for (t, k), value in usages.items():
        require(value <= caps[k][t - origin], f"{phase} resource cap {k} day {t}")
    for k, value in totals.items():
        require(sum(q for (_, r), q in usages.items() if r == k) <= value, f"{phase} total cap {k}")
    if phase == "POST":
        for row in inst.plan:
            v = sum(starts.get((row.day, a), 0) for a in row.activities)
            require(v <= row.quantity if inst.plan_mode == "UPPER" else v == row.quantity, f"normal plan {row.source}")


def _check_stock(inst: Instance, stock):
    node = Counter()
    for s, q in stock.items():
        require(0 <= q <= inst.state_caps[s], f"stock bound {s}")
        node[s[0]] += q
    for n, q in node.items():
        require(q <= inst.node_caps[n], f"shared node storage cap {n}")


@dataclass(frozen=True)
class Trace:
    terminal: Mapping[State, int]
    prep_cost: Fraction
    on_time: int
    backlog_vehicle_days: int
    terminal_unfilled: int


def replay(inst: Instance, phase: str, starts: Starts, deliveries: Deliveries,
           *, scenario: str | None = None, protection: Mapping[State, int] | None = None) -> Trace:
    """Verify a supplied schedule and delivery ledger. No search for feasible decisions."""
    require(phase in {"PRE", "POST"}, "unknown replay phase")
    validate_bto_bindings(inst)
    require((scenario is None and protection is None) if phase == "PRE"
            else (scenario in inst.scenarios and protection is not None), "invalid reveal/recourse signature")
    require(phase == "POST" or not deliveries, "delivery before reveal")
    starts_by_day = defaultdict(list)
    load = Counter()
    fee = Fraction(0)
    for (t, aid), q in starts.items():
        require(aid in inst.activities and type(t) is int and t in inst.start_days(aid, phase), f"illegal start {aid} day {t}")
        count(q, "start quantity")
        if not q:
            continue
        a = inst.activities[aid]
        starts_by_day[t].append((a, q))
        for r, v in a.uses:
            load[t, r] += v * q
        if phase == "PRE":
            fee += a.pre_cost * q
    _load_bounds(inst, phase, load, scenario, starts)
    deliveries_by_day = defaultdict(list)
    for (t, oid), q in deliveries.items():
        require(oid in inst.orders and type(t) is int and t in inst.post_days and t >= inst.orders[oid].release,
                f"illegal delivery day for {oid}")
        deliveries_by_day[t].append((inst.orders[oid], count(q, "delivery quantity")))
    stock = Counter()
    receipts = defaultdict(Counter)
    if phase == "POST":
        require(set(protection) <= inst.terminal.allowed, "foreign protection state")
        for state, q in protection.items():
            stock[state] = count(q, "revealed protective stock")
        for lot in inst.opening_lots:
            stock[lot.state] += lot.quantity
        for lot in inst.history:
            receipts[lot.day][lot.state] += lot.quantity
        _check_stock(inst, stock)
    sequence = {a: k for k, a in enumerate(zero_order(inst))}
    on_time, backlog = 0, 0
    balance = {o.id: o.quantity for o in inst.orders.values()} if phase == "POST" else {}
    days = (*inst.pre_days, 0) if phase == "PRE" else inst.post_days
    for t in days:
        stock.update(receipts[t])
        _check_stock(inst, stock)
        for a, q in sorted(starts_by_day[t], key=lambda x: sequence[x[0].id] if x[0].lead == 0 else len(sequence)):
            for state, units in a.inputs:
                require(stock[state] >= units * q, f"insufficient stock before {a.id} day {t}: {state}")
                stock[state] -= units * q
            target = receipts[t + a.lead] if a.lead else stock
            for state, units in a.outputs:
                target[state] += units * q
            _check_stock(inst, stock)
        for o, q in deliveries_by_day[t]:
            require(q <= stock[o.shipment] and q <= balance[o.id], f"negative BTO stock or overdelivery: {o.id}")
            stock[o.shipment] -= q
            balance[o.id] -= q
            if t <= o.due:
                on_time += q
        if phase == "PRE" and t < 0:
            fee += sum(inst.holding[state] * q for state, q in stock.items() if q)
        if phase == "POST":
            backlog += sum(backlog_at_close(t, o.due, balance[o.id]) for o in inst.orders.values())
    terminal = +stock
    if phase == "PRE":
        policy = inst.terminal
        require(terminal.keys() <= policy.allowed, "unqualified protective terminal stock")
        g = sum(terminal[x] for x in policy.shared)
        m = sum(terminal[x] for x in policy.modules)
        require(g >= policy.min_shared and m >= policy.min_modules, "terminal policy minimum not met")
        require(policy.fixed_shared is None or g == policy.fixed_shared, "fixed shared amount differs")
        require(policy.fixed_total is None or g + m == policy.fixed_total, "fixed total amount differs")
        require(fee <= inst.budget, "preparation budget exceeded")
        at_reveal = terminal.copy()
        for lot in inst.opening_lots:
            at_reveal[lot.state] += lot.quantity
        _check_stock(inst, at_reveal)
    return Trace(dict(terminal), fee, on_time, backlog, sum(balance.values()))


def joint_objectives(inst: Instance, prep: Starts, recourse: Mapping[str, tuple[Starts, Deliveries]],
                     *, on_time_floor: int | None = None, backlog_ceiling: int | None = None):
    """Check both locks on the same recourse ledger per effective scenario."""
    require(set(recourse) == set(inst.scenarios), "incomplete or foreign recourse scenarios")
    require(backlog_ceiling is None or on_time_floor is not None, "level two lock requires level one lock")
    if on_time_floor is not None:
        count(on_time_floor, "on-time floor")
    if backlog_ceiling is not None:
        count(backlog_ceiling, "backlog ceiling")
    policy = replay(inst, "PRE", prep, {})
    traces = {}
    for s, (starts, delivery) in recourse.items():
        trace = replay(inst, "POST", starts, delivery, scenario=s, protection=policy.terminal)
        require(on_time_floor is None or trace.on_time >= on_time_floor, f"{s}: first objective lock")
        require(backlog_ceiling is None or trace.backlog_vehicle_days <= backlog_ceiling, f"{s}: second objective lock")
        traces[s] = trace
    return (min(t.on_time for t in traces.values()), max(t.backlog_vehicle_days for t in traces.values()),
            policy.prep_cost), traces

"""Static V3.0.1 Direct planning. This module neither builds nor calls a solver."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from dataclasses import fields, is_dataclass
from fractions import Fraction
from itertools import product
from pathlib import Path

from .adapter import ROOT, compile_instance, fingerprint, load_candidate, require
from .formula import backlog_days_for_unit

START = "START"
RECEIPT = "RECEIPT"
MODEL_SCHEMA = "v301-canonical-math/1"
RESULT_FIELDS = (
    "manifest_sha256", "call_id", "model_instance_sha256", "execution_profile_sha256", "clock",
    "purpose", "algorithm", "solver_version", "seed", "threads", "stage", "prior_locks",
    "status", "incumbent_objective", "best_bound", "gap", "exact_objective", "proof_status",
    "runtime_seconds", "nodes", "max_inventory_residual", "max_capacity_residual",
    "prep_policy", "scenario_ledger", "worst_otd_rhs_ids", "worst_bd_rhs_ids",
    "remaining_unfilled_by_scenario", "source_identity", "raw_log_sha256",
)
LEVELS = ("MAX_MIN_ON_TIME_VEHICLES", "MIN_MAX_BACKORDER_VEHICLE_DAYS", "MIN_PRE_INCREMENTAL_COST")


def normalized(value):
    """Encode semantic numbers exactly without conflating Boolean, NULL or text."""
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, (int, float, Fraction)):
        n = Fraction(str(value))
        return n.numerator if n.denominator == 1 else {"rational": [n.numerator, n.denominator]}
    if is_dataclass(value):
        return {f.name: normalized(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, dict):
        require(all(isinstance(k, str) for k in value), "normalize keyed records before serialization")
        return {k: normalized(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [normalized(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted((normalized(v) for v in value), key=_sort_key)
    raise TypeError(f"Unsupported value for canonicalization: {type(value).__name__}")


def _sort_key(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def semantic_hash(value) -> str:
    return fingerprint(normalized(value))


def mathematical_body(inst) -> dict:
    """Capture the compiled constraints, ignoring labels of generated BTO states and risk aliases."""
    ordered = sorted(inst.orders.values(), key=lambda o: tuple(sorted(o.members)))
    order_ids = {o.id: f"O{idx}" for idx, o in enumerate(ordered)}
    activities = {o.assembly: f"ASSEMBLE::{order_ids[o.id]}" for o in ordered}
    states = {o.shipment: [o.shipment[0], ["ORDER", order_ids[o.id]]] for o in ordered}
    pooled = {s: b for s, b in inst.finished_states.items() if b.owner_order is None}
    for s in pooled:
        states[s] = [s[0], ["POOL", s[1]]]

    def state(v):
        return states[v] if v in states else [v[0], ["MATERIAL", v[1]]]

    def activity(aid):
        return activities.get(aid, aid)

    for a in inst.activities:
        require(a in activities or not a.startswith("ASSEMBLE::O"), "canonical order ID collision")
    body_orders = [(order_ids[o.id], o.quantity, o.release, o.due, state(o.shipment), activity(o.assembly))
                   for o in ordered]
    body_activities = sorted(
        (activity(a.id), a.kind, a.lead,
         sorted((state(v), q) for v, q in a.inputs),
         sorted((state(v), q) for v, q in a.outputs), sorted(a.uses), a.pre_cost,
         order_ids[a.order_id] if a.order_id is not None else None)
        for a in inst.activities.values()
    )
    masks = {
        "allowed": sorted(state(s) for s in inst.terminal.allowed),
        "shared": sorted(state(s) for s in inst.terminal.shared),
        "modules": sorted(state(s) for s in inst.terminal.modules),
        "min_shared": inst.terminal.min_shared, "min_modules": inst.terminal.min_modules,
        "fixed_shared": inst.terminal.fixed_shared, "fixed_total": inst.terminal.fixed_total,
    }
    return {
        "schema": MODEL_SCHEMA, "nodes": sorted(inst.nodes), "states": sorted(state(s) for s in inst.states),
        "activities": body_activities, "orders": body_orders,
        "pre_days": inst.pre_days, "post_days": inst.post_days, "reveal": "0-PRE receipts before 0-POST",
        "order_timing": "BTO both start and deliver on or after order release",
        "events": ["arrivals", "zero-lead topological starts", "other starts", "delivery", "daily close"],
        "resource_clock": START, "units": inst.resource_units,
        "pre_daily": inst.pre_caps, "post_nominal": inst.post_nominal_caps,
        "pre_totals": inst.pre_totals, "post_totals": inst.post_totals,
        "risks": sorted((_sort_key(normalized(s.post_caps)) for s in inst.scenarios.values())),
        "opening": sorted((state(x.state), x.quantity) for x in inst.opening_lots),
        "history": sorted((state(x.state), x.day, x.quantity) for x in inst.history),
        "plan_mode": inst.plan_mode,
        "normal_plan": sorted((r.day, r.quantity, tuple(sorted(activity(a) for a in r.activities))) for r in inst.plan),
        "state_caps": sorted((state(s), q) for s, q in inst.state_caps.items()), "node_caps": inst.node_caps,
        "stock_slots_per_item": 1, "ordinary_prep_transfer": 0,
        "budget": inst.budget, "holding": sorted((state(s), q) for s, q in inst.holding.items()),
        "cost_accounting": "incremental PRE activities plus PRE close; no pipeline, setup or POST cost",
        "terminal_mask": masks, "objectives": inst.objectives,
        "backlog": "sum end-of-day balances from due to H-1, inclusive, one day per period",
        "locks": "sequential exact levels, common PRE and same recourse ledger per effective scenario",
        "integer_domains": ["activity", "inventory", "order service"],
        **({"pooled_finished_configurations": sorted((state(s), b.product_config) for s, b in pooled.items())}
           if pooled else {}),
    }


def _policies(candidate, e):
    comp = candidate.data["comparison"]
    if candidate.case == "A":
        return sorted(comp["terminal_mask_states"])
    if e["settings"]["policy_comparison"] == comp["fixed_share_scope_id"]:
        return ["OPEN"]
    return sorted(comp["strategies"])


def run_identity(model_sha, source_sha, execution):
    """A solver seed belongs to the run profile. None is never treated as zero."""
    return semantic_hash({"spec": "v301-canonical-run/1", "model": model_sha,
                          "source": source_sha, "execution": execution})


def canonical_aliases(candidates) -> tuple[list[dict], dict]:
    rows, counts = [], {}
    seen = set()
    for c in candidates:
        sources = c.data["sources_sha256"]
        identity = {
            "case": c.case, "evidence": c.data["evidence_admission"],
            "parameter_contract": c.data["schema_version"],
            "model_pdf_sha256": sources[c.data["pdf_model_source"]],
            "v301_boundary_sha256": sources["docs/v301_preconditions_and_caseB_exact_witness_audit_v1.md"],
        }
        if c.case == "A":
            identity["original_data_sha256"] = sources["../2020_dataset_OfAutomotiveProductionNetwork.xlsb"]
        else:
            identity["independent_synthetic_sha256"] = semantic_hash(
                (c.data["compiled_network"], c.data["initial_state"], c.data["accounting_and_boundaries"])
            )
        source_sha = semantic_hash(identity)
        data_groups, math_groups, run_groups = defaultdict(list), defaultdict(list), defaultdict(list)
        experiments = c.data["experiments"]
        for e in experiments:
            old_id = e["experiment_id"]
            s = e["settings"]
            # Source candidates have no execution settings; do not infer a seed or solver profile.
            require(not any("seed" in k.lower() or k.lower() in {"solver", "threads"} for k in s),
                    "new execution settings require separate registration")
            setting_sha = semantic_hash(s)
            policy_hash = {}
            # Materialize every applicable policy through the same compiler contract.
            for p in _policies(c, e):
                inst = compile_instance(c, old_id, p)
                policy_hash[p] = semantic_hash(mathematical_body(inst))
            model_sha = semantic_hash({"variant": "FULL_CASE_FROZEN_CANDIDATE", "policy_models": policy_hash})
            run_sha = run_identity(model_sha, source_sha, {
                "algorithm": None, "solver": None, "version": None, "seed": None, "threads": None,
            })
            data_groups[setting_sha].append(old_id)
            math_groups[model_sha].append(old_id)
            run_groups[run_sha].append(old_id)
            for alias in [old_id, *e["aliases"]]:
                require((c.case, alias) not in seen, f"duplicate historical ID: {c.case}/{alias}")
                seen.add((c.case, alias))
                rows.append({
                    "case": c.case, "historical_id": alias, "declared_experiment_id": old_id,
                    "historical_role": "DECLARED" if old_id == alias else "FROZEN_ALIAS",
                    "canonical_config_id": f"V301-{c.case}-{run_sha}",
                    "math_sha256": model_sha, "canonical_input_sha256": run_sha,
                    "source_identity_sha256": source_sha, "source_config_sha256": c.input_sha256,
                    "settings_sha256": setting_sha, "seed": "UNSPECIFIED",
                    "model_policy_sha256": _sort_key(policy_hash), "relation": "",
                })
        reps = {id: members[0] for members in run_groups.values() for id in members}
        for row in (x for x in rows if x["case"] == c.case):
            id = row["declared_experiment_id"]
            row["reference_declared_id"] = reps[id]
            if row["historical_role"] == "FROZEN_ALIAS":
                row["relation"] = "METADATA_ALIAS_TO_DECLARED"
            elif id == reps[id]:
                row["relation"] = "CANONICAL_REPRESENTATIVE"
            elif reps[id] in data_groups[row["settings_sha256"]]:
                row["relation"] = "NUMERIC_SETTINGS_EQUIVALENT"
            else:
                row["relation"] = "DIFFERENT_SETTINGS_IDENTICAL_MATH"
        counts[c.case] = {
            "declared_ids": len(experiments),
            "registered_aliases": sum(len(e["aliases"]) for e in experiments),
            "unique_numeric_settings": len(data_groups),
            "unique_mathematical_configurations": len(math_groups),
            "unique_canonical_configs": len(run_groups),
            "numeric_groups": [v for v in data_groups.values() if len(v) > 1],
            "compiled_groups": [v for v in run_groups.values() if len(v) > 1],
        }
    return rows, counts


def case_b_fixtures(candidate) -> list[dict]:
    """Explicit small synthetic fixtures using the two product chains of frozen Case B."""
    network = candidate.data["compiled_network"]
    rates = [r for r in network["activity_rows"] if r["phase"] == "PRE_POST"]
    require([r["prep_incremental_cost"] for r in rates] == [1, .25, .5, .5, .25, .25]
            and [a["lead"] for a in network["activity_rows"]] == [1, 1, 1, 1, 1, 1, 0, 0],
            "Case B source traceability: activity lead or economics changed")
    resources = list(network["resources_by_unit"])
    base = {
        "variant": "INDEPENDENT_SYNTHETIC_DIRECT_VALIDATION_ONLY",
        "activity_rows": [{k: v for k, v in a.items() if k != "resource_offset_days"}
                          for a in network["activity_rows"]],
        "legal_states": network["legal_states"], "resources_by_unit": network["resources_by_unit"],
        "nodes": network["nodes"], "volume_per_in_hand_item": 1, "item_cap": 24, "node_cap": 25,
        "E": 0, "transfer_from_normal": False, "historical_pipeline": [],
        "holding_cost": Fraction(1, 16), "pipeline_or_setup_fees": 0,
        "cost_scope": "incremental PRE including holding only", "objectives": LEVELS,
        "day_order": "PRE complete through 0-minus; POST arrivals then zero-lead then other starts then delivery and close",
        "post_backlog_clock": "due through H-1 end-of-day, inclusive", "domain": "integer",
        "reveal": "full POST trajectory at 0 after PRE receipts", "post_normal_plan": None,
        "post_terminal": "no starts with completion after H-1",
        "backlog_priority": "lock worst on-time then minimize worst BD then lock both and minimize PRE cost",
    }

    def post(h, buy):
        return {r: [buy if r == "BUY" else 2] * h for r in resources}

    def order(part, due):
        return {"id": part, "release": 0, "due": due, "demand": 1,
                "assembly": f"ASSEMBLE_{part}", "delivery_state": ["O", f"P_{part}"]}

    fixtures = []
    for k in (0, 1):
        c = post(5, 0)
        scenarios = {}
        for p, other in (("A", "B"), ("B", "A")):
            scenarios[f"{p}_OPEN"] = {**c, "PROC": [k, 2, 2, 2, 2], f"ASM_{other}": [0, 0, 0, 2, 2]}
        fixtures.append({
            **base, "fixture_id": f"B_T3_N2_K{k}", "clock": "START_AND_RECEIPT_PROVEN_EQUIVALENT",
            "pre_days": [-4, -3, -2, -1], "post_days": [0, 1, 2, 3, 4],
            "pre_budget": 8, "pre_total_purchase": 2, "post_total_purchase": 0,
            "pre_start_capacity": {"BUY": [2] * 4, "UT": [2] * 4, "PROC": [2] * 4, "TO": [2] * 4},
            "pre_buy_receipt_days": [-4, -3, -2, -1, "0-"], "pre_buy_receipt_capacity": [2] * 5,
            "pre_activity_ids": [a["id"] for a in rates],
            "protection_terminal": [["T", "G"], ["T", "M_A"], ["T", "M_B"]],
            "normal_opening": [["O", "H_A", 1], ["O", "H_B", 1]], "orders": [order("A", 2), order("B", 2)],
            "post_caps": scenarios, "test_type": "T3_THREE_LEVEL", "k": k,
            "purpose": "all three lexicographic levels and physical use of one shared pool with two product-specific interruptions",
        })
    for clock in (START, RECEIPT):
        rise = post(8, 1)
        fixtures.append({
            **base, "fixture_id": f"B_BUY_RECOVERY_{clock}", "clock": clock,
            "pre_days": [-1], "post_days": list(range(8)), "pre_budget": 0, "pre_total_purchase": 0,
            "post_total_purchase": 1, "pre_activity_ids": [], "pre_start_capacity": {},
            "pre_buy_receipt_days": [-1, "0-"], "pre_buy_receipt_capacity": [0, 0],
            "normal_opening": [["O", "H_A", 1]], "protection_terminal": [],
            "orders": [order("A", 5)], "post_caps": {"NR": rise, "SUPPLY_RECOVERY": {**rise, "BUY": [0, 0, 1, 1, 1, 1, 1, 1]}},
            "test_type": "RISE_CLOCK", "purpose": "purchase risk clock changes first physical arrival and due-date performance with one POST contract unit",
        })
        fixtures.append({
            **base, "fixture_id": f"B_BUY_BOUNDARY_{clock}", "clock": clock,
            "pre_days": [-2, -1], "post_days": list(range(5)), "pre_budget": 1, "pre_total_purchase": 1,
            "post_total_purchase": 0, "pre_activity_ids": ["BUY_G"],
            "pre_start_capacity": {"BUY": [0, 1]}, "pre_buy_receipt_days": [-2, -1, "0-"], "pre_buy_receipt_capacity": [0, 1, 0],
            "normal_opening": [["O", "H_A", 1]], "protection_terminal": [["U", "G"]],
            "orders": [order("A", 3)], "post_caps": {"NO_POST_ACQUISITION": post(5, 0)},
            "test_type": "BOUNDARY_BUDGET", "purpose": "day-zero stocked receipt and one day of holding affect budget-feasible protective acquisition",
        })
    for fixture in fixtures:
        offset = int(fixture["clock"] == RECEIPT)
        fixture["materialized_purchase_charge_offset"] = offset
        fixture["nonpurchase_charge_offset"] = 0
        fixture["contract_charge_offset"] = 0
    return fixtures


def _metrics(delivery, orders, H):
    on_time = 0
    backlog = 0
    for o in orders:
        day = delivery.get(o["id"])
        if day is not None and day <= o["due"]:
            on_time += 1
        backlog += backlog_days_for_unit(day, o["due"], H)
    return on_time, backlog


def _t3_options(fixture, p, caps):
    """Enumerate useful conversions and construct earliest feasible delivery per part."""
    H = len(fixture["post_days"])
    g, ma, mb = p
    on_hand = {"A": ma, "B": mb}
    useful_days = [(part, t) for part in ("A", "B") for t in range(H - 2)]
    rows = set()
    for uses in product([None, *useful_days], repeat=g):
        available = {part: 1 for part, q in on_hand.items() if q}
        load = defaultdict(int)
        for item in uses:
            if item is None:
                continue
            part, t = item
            load[t] += 1
            available[part] = min(available.get(part, H), t + 2)
        if any(q > caps["PROC"][t] for t, q in load.items()):
            continue
        # Only one delivery of each part. Shared ship/assembly capacities are 2.
        # Later delivery or withholding cannot improve either objective.
        dates = {part: next((t for t in range(day, H) if caps[f"ASM_{part}"][t] > 0), None)
                 for part, day in available.items()}
        rows.add(_metrics(dates, fixture["orders"], H))
    return rows


def _levels(policies):
    """Finite physical envelopes. Returns all retained terminal/count policies at each level."""
    z = max(min(max(q[0] for q in sc) for sc in rs) for _, rs in policies.values())
    first = {p: (c, rs) for p, (c, rs) in policies.items()
             if all(any(q[0] >= z for q in sc) for sc in rs)}
    b = min(max(min(q[1] for q in sc if q[0] >= z) for sc in rs) for _, rs in first.values())
    second = {p: c for p, (c, rs) in first.items()
              if all(any(q[0] >= z and q[1] <= b for q in sc) for sc in rs)}
    c = min(second.values())
    return {"z1": z, "z2": b, "z3": c, "level_1_policies": sorted(first),
            "level_2_policies": sorted(second), "level_3_policies": sorted(p for p, v in second.items() if v == c)}


def reference_fixture(f):
    """Independent finite enumeration of these six small certification fixtures."""
    H = len(f["post_days"])
    if f["test_type"] == "T3_THREE_LEVEL":
        require(f["pre_total_purchase"] == 2 and all(q >= 2 for q in f["pre_buy_receipt_capacity"])
                and all(min(q) >= 2 for q in f["pre_start_capacity"].values())
                and f["post_total_purchase"] == 0, "invariant-clock proof no longer applies")
        policies = {}
        for p in product(range(3), repeat=3):
            if sum(p) <= 2:
                g, a, b = p
                # G arrives at T at 0 via (-2,-1). Modules complete at T at 0 via (-3,-2,-1).
                least_pre = Fraction(5 * g + 7 * (a + b), 4)
                policies[p] = (least_pre, [_t3_options(f, p, c) for c in f["post_caps"].values()])
        result = _levels(policies)
        k = f["k"]
        assert (result["z1"], result["z2"], result["z3"]) == (1, 1, Fraction(7, 2) if k == 0 else Fraction(5, 2))
        prep = ([[-3, "BUY_G", 2], [-2, "SHIP_G", 2], [-1, "MAKE_A", 1], [-1, "MAKE_B", 1]]
                if k == 0 else [[-2, "BUY_G", 2], [-1, "SHIP_G", 2]])
        scenarios = {}
        for opened, closed in (("A", "B"), ("B", "A")):
            starts = ([[0, f"SHIP_{opened}", 1], [0, f"SHIP_{closed}", 1]] if k == 0 else
                      [[0, f"MAKE_{opened}", 1], [1, f"MAKE_{closed}", 1],
                       [1, f"SHIP_{opened}", 1], [2, f"SHIP_{closed}", 1]])
            scenarios[f"{opened}_OPEN"] = {
                "post_starts": [*starts, [2, f"ASSEMBLE_{opened}", 1], [3, f"ASSEMBLE_{closed}", 1]],
                "deliveries": {opened: 2, closed: 3},
            }
        return {**result, "enumerated_policies": len(policies),
                "attaining_pre_starts": prep, "attaining_scenario_ledger": scenarios}
    if f["test_type"] == "RISE_CLOCK":
        dates = {}
        for s, c in f["post_caps"].items():
            possible = [u + 4 for u in range(H - 4) if c["BUY"][u + (f["clock"] == RECEIPT)] >= 1]
            dates[s] = {"A": min(possible, default=None)}
        val = [_metrics(d, f["orders"], H) for d in dates.values()]
        ledgers = {}
        for sc, date in dates.items():
            t = date["A"]
            starts = [] if t is None else [[t - 4, "BUY_G", 1], [t - 3, "SHIP_G", 1], [t - 2, "MAKE_A", 1],
                                           [t - 1, "SHIP_A", 1], [t, "ASSEMBLE_A", 1]]
            ledgers[sc] = {"post_starts": starts, "deliveries": date}
        return {"z1": min(q[0] for q in val), "z2": max(q[1] for q in val), "z3": 0,
                "attaining_pre_starts": [], "attaining_scenario_ledger": ledgers}
    if f["test_type"] == "BOUNDARY_BUDGET":
        ledger = []
        policies = {(0,): (Fraction(0), [{_metrics({}, f["orders"], H)}])}
        for day, cap in zip(f["pre_days"], f["pre_start_capacity"]["BUY"]):
            arrival = day + 1
            applicable = cap if f["clock"] == START else f["pre_buy_receipt_capacity"][
                f["pre_buy_receipt_days"].index("0-" if arrival == 0 else arrival)]
            fee = 1 + f["holding_cost"] * (-arrival)
            ledger.append({"start": day, "arrival": "0-" if arrival == 0 else arrival,
                           "quota": applicable, "cost": fee})
            if applicable and fee <= f["pre_budget"]:
                policies[(1,)] = (fee, [{_metrics({"A": 3}, f["orders"], H)}])
        result = _levels(policies)
        starts = [[0, "SHIP_G", 1], [1, "MAKE_A", 1], [2, "SHIP_A", 1], [3, "ASSEMBLE_A", 1]]
        attained = result["z1"] == 1
        return {**result, "starts_reviewed": ledger, "attaining_pre_starts": [[-1, "BUY_G", 1]] if attained else [],
                "attaining_scenario_ledger": {"NO_POST_ACQUISITION": {
                    "post_starts": starts if attained else [], "deliveries": {"A": 3 if attained else None}}}}
    raise ValueError("untracked fixture type")


def make_manifest(candidates, counts):
    a, b = candidates
    fixtures = case_b_fixtures(b)
    profile = {
        "algorithm": "Direct finite-scenario integer extensive form",
        "solver_version": None, "version_resolution": "requires separate signed execution authorization",
        "seed": 0, "threads": 1, "time_limit_seconds_per_call": 30, "mip_gap": 0, "mip_gap_abs": 0,
        "feasibility_tol": Fraction(1, 100_000_000), "int_feas_tol": Fraction(1, 1_000_000_000),
        "solver_soft_mem_gb": 1, "solver_mem_gb": 2, "worker_count": 1,
        "execute_on_timeout": False, "retry_limit": 0, "status": "PROPOSED_NOT_AUTHORIZED",
    }
    expected = {
        "B_T3_N2_K0": (1, 1, Fraction(7, 2)), "B_T3_N2_K1": (1, 1, Fraction(5, 2)),
        "B_BUY_RECOVERY_START": (0, 1, 0), "B_BUY_RECOVERY_RECEIPT": (1, 0, 0),
        "B_BUY_BOUNDARY_START": (1, 0, 1), "B_BUY_BOUNDARY_RECEIPT": (0, 2, 0),
    }
    calls, references = [], []
    registry = b.data["sources_sha256"]
    immutables = {
        "case_a_config_sha256": a.input_sha256, "case_b_config_sha256": b.input_sha256,
        "model_pdf_sha256": registry[b.data["pdf_model_source"]],
        "case_a_public_xlsb_sha256": registry["../2020_dataset_OfAutomotiveProductionNetwork.xlsb"],
        "case_b_synthetic_source_sha256": semantic_hash((b.data["compiled_network"], b.data["initial_state"])),
        "formula_convention_sha256": registry["docs/v301_preconditions_and_caseB_exact_witness_audit_v1.md"],
    }
    for spec in fixtures:
        fid = spec["fixture_id"]
        math = {k: v for k, v in spec.items() if k not in {"fixture_id", "purpose"}}
        sha = semantic_hash(math)
        ref = reference_fixture(spec)
        vals = tuple(ref[k] for k in ("z1", "z2", "z3"))
        require(vals == expected[fid], f"{fid}: independent certificate differs from predeclared bounds")
        gate = "G1_CLOCK_INVARIANT" if spec["clock"].endswith("EQUIVALENT") else "G2_CLOCK_DIAGNOSTIC"
        backend = "RECEIPT_CLOCK_BACKEND_REQUIRED" if spec["clock"] == RECEIPT else "DIRECT_BACKEND_REQUIRED"
        references.append({"fixture_id": fid, "math_sha256": sha, "gate": gate, "clock": spec["clock"],
                           "full_input": math, "analytic_reference": ref,
                           "reference_sha256": semantic_hash(ref), "formal_case": False})
        for stage, name in enumerate(LEVELS, 1):
            lock_vals = {str(i): vals[i - 1] for i in range(1, stage)}
            pre_id = f"{fid}-L{stage - 1}" if stage > 1 else None
            body = {"mathematical_input_sha256": sha, "profile_sha256": semantic_hash(profile),
                    "stage": stage, "locks": lock_vals, "objective": name,
                    "attainment_requires_prior_certificates": pre_id, "source_identity": immutables}
            calls.append({
                **body, "call_id": f"{fid}-L{stage}", "fixture_id": fid, "gate": gate,
                "clock": spec["clock"], "expected_stage_optimum": vals[stage - 1],
                "eligibility": backend, "execution_authorized": False,
                "call_sha256": semantic_hash({k: v for k, v in body.items()
                                               if k != "attainment_requires_prior_certificates"}),
            })
    require(len({row["call_sha256"] for row in calls}) == 18 and len(calls) == 18, "duplicate or missing calls")
    return normalized({
        "schema": "v301-direct-validation-plan/1", "state": "STATIC_REVIEWED_CANDIDATE_NOT_AUTHORIZED",
        "execution_authorized": False, "case_a_solver_calls_planned": 0, "planned_calls": 18,
        "gates": {
            "G1_CLOCK_INVARIANT": {"call_cap": 6, "execution_authorized": False},
            "G2_CLOCK_DIAGNOSTIC": {"call_cap": 12, "execution_authorized": False, "requires_new_authorization": True},
        },
        "source_identities": immutables, "full_candidate_config_statistics": counts,
        "run_profile": profile, "run_profile_sha256": semantic_hash(profile),
        "schedule_is_prefix_only": True, "do_not_continue_after_failed_certificate": True,
        "fixtures": references, "calls": calls, "shared_results_required_fields": RESULT_FIELDS,
        "observed": {"gurobi_initializations": 0, "optimize_calls": 0, "requested_tasks_executed": 0},
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path, help="Empty output directory for the two generated files")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    args_csv = args.output_dir / "V3.0.1_experiment_id_aliases.csv"
    args_json = args.output_dir / "v301_direct_validation_manifest.json"
    require(not args_csv.exists() and not args_json.exists(), "refusing to overwrite an existing artifact")
    candidates = tuple(load_candidate(case, ROOT) for case in ("A", "B"))
    rows, counts = canonical_aliases(candidates)
    manifest = make_manifest(candidates, counts)
    with args_csv.open("x", newline="", encoding="utf-8-sig") as file:
        w = csv.DictWriter(file, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with args_json.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(manifest, file, ensure_ascii=False, indent=2, sort_keys=True)
        file.write("\n")
    print(json.dumps({"alias_rows": len(rows), "canonical_counts": counts, "planned_calls": manifest["planned_calls"]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

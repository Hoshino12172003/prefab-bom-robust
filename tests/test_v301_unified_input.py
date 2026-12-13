"""Independent static checks for the frozen V3.0.1 input adapter."""
from collections import Counter
from dataclasses import replace
from fractions import Fraction
from itertools import product
from pathlib import Path

import csv
import pytest

from prefab_v301 import InputError, compile_instance, load_candidate
from prefab_v301.adapter import HASHES, OBJECTIVES, ROOT, Scenario, fingerprint
from prefab_v301.parameter_mapping import build_mapping
from prefab_v301.verification import (
    audit_case_a,
    audit_case_b,
    audit_risk,
    equivalent_experiment_groups,
    joint_objectives,
    replay,
    validate_instance,
    zero_order,
)


@pytest.fixture(scope="module")
def cases():
    return load_candidate("A"), load_candidate("B")


@pytest.fixture(scope="module")
def a_base(cases):
    return compile_instance(cases[0], "BASE", "unrestricted")


@pytest.fixture(scope="module")
def b_base(cases):
    return compile_instance(cases[1], "BASE", "OPEN")


def selected(candidate, **updates):
    expected = {**candidate.data["full_baseline_settings"], **updates}
    matches = [r["experiment_id"] for r in candidate.data["experiments"]
               if fingerprint(r["settings"]) == fingerprint(expected)]
    assert len(matches) == 1
    return matches[0]


def b_prep(u, g, ta, tb, oa, ob):
    return {
        (-4, "BUY_G"): u + g + ta + tb + oa + ob,
        (-3, "SHIP_G"): g + ta + tb + oa + ob,
        (-2, "MAKE_A"): ta + oa,
        (-2, "MAKE_B"): tb + ob,
        (-1, "SHIP_A"): oa,
        (-1, "SHIP_B"): ob,
    }


def a_reference(cases):
    return {
        (-22, activity): q
        for component, q in cases[0].data["incremental_costs"]["kit"].items()
        for activity in [f"BUY@battery-supplier_trans:{component}",
                         f"battery-supplier_trans::battery-supplier_prod::{component}"]
    } | {
        (-2, "battery-supplier_prod::battery-supplier_inv::BEV"): 1,
        (-1, "battery-supplier_inv::zp7::BEV"): 1,
    }


def test_parameter_contract_and_generated_crosswalk(cases):
    generated = build_mapping(cases)
    with (ROOT / "docs" / "V3.0.1_parameter_mapping.csv").open(encoding="utf-8-sig", newline="") as f:
        assert list(csv.DictReader(f)) == generated
    assert len({x["parameter_id"] for x in generated}) == 184
    assert Counter(r["mapping_status"] for r in generated) == {
        "MAPPED_RUNTIME": 125, "DISABLED_IN_SCOPE": 21, "PROVENANCE_ONLY": 17,
        "UNRESOLVED_NULL": 17, "OUTPUT_AFTER_CERTIFICATION": 2,
        "STATIC_WITNESS_ONLY": 1, "LEGACY_ONLY": 1,
    }
    assert all(r["unit"] and r["normalized_index"] and r["code_binding"]
               and r["formal_experiment_admitted"] == "false" for r in generated)
    assert all(r["value"] == r["raw_value"] == "null" and r["case"] == "A"
               for r in generated if r["mapping_status"] == "UNRESOLVED_NULL")


def test_frozen_case_isolation(cases, a_base, b_base):
    a, b = cases
    assert a_base.input_sha256 == HASHES["A"] != HASHES["B"] == b_base.input_sha256
    assert set(a_base.states).isdisjoint(b_base.states)
    assert set(a_base.resource_units).isdisjoint(b_base.resource_units)
    assert a_base.objectives == b_base.objectives == OBJECTIVES
    assert a_base.evidence_admission == "PARAMETERIZED_CONDITIONAL_READY"
    assert b_base.evidence_admission == "SYNTHETIC_CASE_READY"
    assert a.data["raw_company_admission"] == "REAL_PARAMETER_CALIBRATION_BLOCK"
    assert "raw_source" not in b.data and b.data["legacy"]["include_in_new_design"] is False
    for candidate, wrong in [(a, "OPEN"), (b, "unrestricted")]:
        with pytest.raises(InputError, match="unknown .* terminal policy"):
            compile_instance(candidate, "BASE", wrong)
    with pytest.raises(InputError, match="unknown or ambiguous experiment"):
        compile_instance(b, "LEGACY", "OPEN")


def test_hash_mismatch_rejected(monkeypatch):
    reading = Path.read_bytes
    target = ROOT / "experiments/configs/v301_caseA_parameter_scenarios_v1.json"
    monkeypatch.setattr(Path, "read_bytes", lambda path: b'{"case":"B"}' if path == target else reading(path))
    with pytest.raises(InputError, match="unexpected SHA-256"):
        load_candidate("A")


@pytest.mark.parametrize("bad_value", [None, -1, 2.5, True])
def test_required_numeric_value_has_no_implicit_fill(cases, bad_value):
    b = cases[1]
    e = b.experiment("BASE")
    invalid = replace(b, data={**b.data, "experiments": [{**e, "settings": {**e["settings"], "state_cap": bad_value}}]})
    with pytest.raises(InputError, match="state cap"):
        compile_instance(invalid, "BASE", "OPEN")


def test_missing_required_field_is_reported(cases):
    b = cases[1]
    e = b.experiment("BASE")
    settings = dict(e["settings"])
    settings.pop("budget")
    invalid = replace(b, data={**b.data, "experiments": [{**e, "settings": settings}]})
    with pytest.raises(InputError, match="missing required field.*budget"):
        compile_instance(invalid, "BASE", "OPEN")


def test_all_experiment_settings_materialize(cases):
    counts = []
    for candidate in cases:
        n = 0
        for e in candidate.data["experiments"]:
            policy = "unrestricted" if candidate.case == "A" else "OPEN"
            inst = compile_instance(candidate, e["experiment_id"], policy)
            assert inst.pre_days == tuple(e["pre_days"])
            assert inst.post_days[-1] == e["settings"]["eval_H"] - 1
            assert set(inst.scenarios) == set(e["effective_risk_scenarios"])
            assert all(s.rhs_sha256 == fingerprint(s.post_caps) for s in inst.scenarios.values())
            n += 1
        counts.append(n)
    assert counts == [89, 80]


def test_equivalent_serialized_setting_ids_stay_distinct(cases):
    a, b = cases
    aa = equivalent_experiment_groups(a)
    bb = equivalent_experiment_groups(b)
    assert aa == (
        ("BASE", "OF.beta.3", "OF.proc_scale.2", "OF.ship_scale.2", "OF.acquisition_scale_other.2", "INT.COST.5"),
        ("OF.proc_scale.1", "INT.COST.2"), ("OF.proc_scale.3", "INT.COST.8"),
        ("OF.ship_scale.1", "INT.COST.4"), ("OF.ship_scale.3", "INT.COST.6"),
    )
    assert bb == (("BASE", "OF.budget.4", "OF.proc_scale.2", "OF.ship_scale.2"),)
    for c, groups, policy in ((a, aa, "unrestricted"), (b, bb, "OPEN")):
        for group in groups:
            compiled = [compile_instance(c, id, policy) for id in group]
            head = compiled[0]
            assert all(x.experiment_id == id and x.budget == head.budget and x.holding == head.holding
                       and x.pre_caps == head.pre_caps and x.activities == head.activities
                       and x.orders == head.orders and x.scenarios == head.scenarios
                       for id, x in zip(group, compiled))


def test_a_bom_capacity_history_and_all_release_overlays(cases):
    a = cases[0]
    assert audit_case_a(a) == dict(R0=(1286, 28000), R1_L1=(1286, 4000), R1_L2=(1286, 6000),
                                   R1_L4=(1286, 10000), R1_L7=(1286, 16000))
    assert a.data["original_order_release"]["value"] is None
    raw = a.data["raw_source"]
    direct = {}
    vins = {r[2] for r in raw["demands"]["rows"]}
    for _, parent, child, q in raw["BOM"]["rows"]:
        if parent in vins and child != parent:
            direct.setdefault(parent, []).append((child, q))
    signatures = {tuple(sorted(r)) for r in direct.values()}
    coverage = Counter(item for signature in signatures for item, _ in signature)
    assert (len(signatures), len(coverage), sum(q > 1 for q in coverage.values())) == (104, 42, 36)


def test_procurement_clock_conflict_is_explicit(cases, b_base):
    b = cases[1]
    receipt_contract = {**b.data["decision_timing"], "resource_rule": "charge daily purchase on receipt"}
    edited = replace(b, data={**b.data, "decision_timing": receipt_contract})
    with pytest.raises(InputError, match="resource timing contract"):
        compile_instance(edited, "BASE", "OPEN")
    # BUY_RISK has zero daily start quota at day 1, but its day-2 receipt slot has quota.
    assert b_base.activities["BUY_G"].lead == 1
    assert b_base.scenarios["BUY_RISK"].post_caps["BUY"][1:3] == (0, 2)
    with pytest.raises(InputError, match="POST resource cap BUY day 1"):
        replay(b_base, "POST", {(1, "BUY_G"): 1}, {}, scenario="BUY_RISK", protection={})
    trace = replay(b_base, "POST", {(2, "BUY_G"): 1}, {}, scenario="BUY_RISK", protection={})
    assert trace.terminal == {("U", "G"): 1, ("O", "H_A"): 6, ("O", "H_B"): 6}


def test_case_a_group_bto_classes_have_independent_release_inputs(cases, a_base):
    for rule in ["R1_L1", "R1_L2", "R1_L4", "R1_L7"]:
        a = cases[0]
        inst = compile_instance(a, selected(a, release=rule), "unrestricted")
        by_members = {o.members: o for o in inst.orders.values()}
        matched = [(o, by_members[o.members]) for o in a_base.orders.values()]
        assert len(matched) == 1286
        assert all(x.due == y.due and x.release <= y.release for x, y in matched)
        assert any(inst.start_days(y.assembly, "POST").start > a_base.start_days(x.assembly, "POST").start
                   for x, y in matched)


def test_a_path_windows_and_reference_cost(cases, a_base):
    a = cases[0]
    arcs = a_base.activities
    for sku in a.data["incremental_costs"]["kit"]:
        inbound = arcs[f"battery-supplier_trans::battery-supplier_prod::{sku}"]
        assert inbound.lead == 20 and inbound.inputs[0][0][1] == inbound.outputs[0][0][1]
    make = arcs["battery-supplier_prod::battery-supplier_inv::BEV"]
    ship = arcs["battery-supplier_inv::zp7::BEV"]
    assert [20, 20 + make.lead, 20 + make.lead + ship.lead] == [20, 21, 22]
    found_windows = []
    for w in range(19, 24):
        inst = compile_instance(a, selected(a, W=w), "unrestricted")
        inbound_id = "battery-supplier_trans->battery-supplier_prod"
        earliest_departure = next((t for t, cap in zip(inst.pre_days, inst.pre_caps[inbound_id])
                                   if cap >= 20 and t + 20 <= 0), None)
        if earliest_departure is not None:
            assert earliest_departure == -22
            trace = replay(inst, "PRE", a_reference(cases), {})
            assert trace.terminal == {("zp7", "BEV"): 1} and trace.prep_cost == Fraction(59, 40)
            found_windows.append(w)
        else:
            assert not any(t + 20 <= 0 and cap > 0 for t, cap in zip(inst.pre_days, inst.pre_caps[inbound_id]))
            with pytest.raises(InputError, match="illegal start"):
                replay(inst, "PRE", a_reference(cases), {})
    assert found_windows == [22, 23]
    policy = replay(a_base, "PRE", a_reference(cases), {})
    post = replay(a_base, "POST", {}, {}, scenario="NR", protection=policy.terminal)
    assert post.terminal[("zp7", "BEV")] == 52 + 200 + 1
    assert sum(1 for lot in a_base.history if lot.day < 14) == 106


def test_original_planned_flows_remain_separate(cases, a_base):
    a = cases[0]
    fixed = compile_instance(a, selected(a, plan_mode="FIXED"), "unrestricted")
    assert a_base.plan_mode == "UPPER" and fixed.plan_mode == "FIXED" and a_base.plan == fixed.plan
    assert len(fixed.plan) == 385
    sku_q = {(r.day, r.activities[0]): r.quantity for r in fixed.plan if "product_per_arc" in r.source}
    groups = [r for r in fixed.plan if "group_per_arc" in r.source]
    assert len(groups) == 20
    assert all(sum(sku_q[r.day, aid] for aid in r.activities if (r.day, aid) in sku_q) == r.quantity == 2000
               for r in groups)
    with pytest.raises(InputError, match="normal plan"):
        replay(fixed, "POST", {}, {}, scenario="NR", protection={})


def test_combined_stock_and_duplicate_lot_rejections(a_base):
    duplicate = replace(a_base, history=(a_base.opening_lots[0], *a_base.history))
    with pytest.raises(InputError, match="lot overlap"):
        validate_instance(duplicate)
    state = ("zp7", "BEV")
    restricted = replace(a_base, state_caps={**a_base.state_caps, state: 252})
    with pytest.raises(InputError, match="stock bound"):
        replay(restricted, "POST", {}, {}, scenario="NR", protection={state: 1})
    zero_history = replace(a_base, state_caps={**a_base.state_caps, state: 51})
    with pytest.raises(InputError, match="stock bound"):
        replay(zero_history, "PRE", {}, {})
    ordinary_at_oem = sum(x.quantity for x in a_base.opening_lots if x.state[0] == "zp7")
    limited = replace(a_base, node_caps={**a_base.node_caps, "zp7": ordinary_at_oem})
    with pytest.raises(InputError, match="shared node storage"):
        replay(limited, "POST", {}, {}, scenario="NR", protection={state: 1})


def test_missing_or_blank_unit_rejected(b_base):
    unitless = replace(b_base, resource_units={**b_base.resource_units, "TO": ""})
    with pytest.raises(InputError, match="resource unit missing"):
        validate_instance(unitless)


def test_a_zero_lead_seat_before_group_assembly(a_base):
    order = zero_order(a_base)
    extract = {aid: i for i, aid in enumerate(order)}
    for oid, o in a_base.orders.items():
        sku = next(p for (node, p), _ in a_base.activities[o.assembly].inputs if p.startswith("Q"))
        convert = f"seat-supplier_prod::seat-supplier_inv::{sku}"
        transport = f"seat-supplier_inv::zp7::{sku}"
        assert extract[convert] < extract[transport] < extract[o.assembly]
    with pytest.raises(InputError, match="illegal start"):
        replay(a_base, "PRE", {(0, convert): 1}, {})


@pytest.mark.parametrize("case_index,expected", [(0, 222), (1, 143)])
def test_recovery_events_aliases_and_known_catalog_counts(cases, case_index, expected):
    assert audit_risk(cases[case_index]) == expected


def test_recovery_endpoint_and_shipping_lag(a_base, cases):
    a = cases[0]
    cat = a.data["risk_catalogs"][a.experiment("BASE")["risk_catalog_id"]]
    event = next(e for e in cat["events"] if e["event_id"] == "T_HIGH")
    assert [Fraction(*x) for x in event["availability_ratio_exact_by_day"][8:18]] == [
        Fraction(1, 4)] * 7 + [Fraction(1, 2), Fraction(3, 4), Fraction(1)]
    assert a_base.activities["battery-supplier_inv::zp7::BEV"].lead == 1
    assert a_base.post_nominal_caps[event["resource"]][17] == event["effective_capacity_by_day"][17]


def test_rm_wrong_risk_recovery_step_is_rejected(cases):
    a = cases[0]
    id = a.experiment("BASE")["risk_catalog_id"]
    cat = a.data["risk_catalogs"][id]
    event = cat["events"][0]
    invalid = {**event, "availability_ratio_exact_by_day": [[1, 1]] * 37}
    catalog = {**cat, "events": [invalid, *cat["events"][1:]]}
    edited = replace(a, data={**a.data, "risk_catalogs": {id: catalog}})
    with pytest.raises(InputError, match="recovery interpolation"):
        audit_risk(edited)


def test_case_b_independent_bom_and_competing_capacity(cases, b_base):
    audit_case_b(cases[1])
    prep = b_prep(0, 0, 0, 0, 2, 2)
    assert replay(b_base, "PRE", prep, {}).terminal == {("O", "M_A"): 2, ("O", "M_B"): 2}
    support = {**b_base.pre_caps, "PROC": (4, 4, 3, 4)}
    with pytest.raises(InputError, match="PRE resource cap PROC"):
        replay(replace(b_base, pre_caps=support), "PRE", prep, {})
    support = {**b_base.pre_caps, "TO": (4, 4, 4, 3)}
    with pytest.raises(InputError, match="PRE resource cap TO"):
        replay(replace(b_base, pre_caps=support), "PRE", prep, {})
    with pytest.raises(InputError, match="total cap BUY"):
        replay(replace(b_base, pre_totals={"BUY": 3}), "PRE", prep, {})


def test_one_g_cannot_make_two_modules(b_base):
    schedule = {(-4, "BUY_G"): 1, (-3, "SHIP_G"): 1, (-2, "MAKE_A"): 1, (-2, "MAKE_B"): 1}
    with pytest.raises(InputError, match="insufficient stock"):
        replay(b_base, "PRE", schedule, {})


def test_invalid_transport_or_zero_lead_cycle(b_base):
    x = b_base.activities["SHIP_G"]
    corrupt = replace(x, outputs=((("T", "M_A"), 1),))
    with pytest.raises(InputError, match="transport changes material"):
        validate_instance(replace(b_base, activities={**b_base.activities, x.id: corrupt}))
    forward = replace(x, lead=0)
    back = replace(x, id="BACK", lead=0, inputs=x.outputs, outputs=x.inputs)
    with pytest.raises(InputError, match="zero-lead activities: cycle"):
        zero_order(replace(b_base, activities={**b_base.activities, x.id: forward, back.id: back}))


@pytest.mark.parametrize("output", ["OEM_A_short_W", "POST_before_arrival", "PRE_day_zero"])
def test_time_and_available_material_negative(cases, b_base, output):
    if output == "OEM_A_short_W":
        b = cases[1]
        short = compile_instance(b, selected(b, W=3), "OPEN")
        with pytest.raises(InputError, match="illegal start"):
            replay(short, "PRE", b_prep(0, 0, 0, 0, 1, 0), {})
    elif output == "POST_before_arrival":
        with pytest.raises(InputError, match="insufficient stock"):
            replay(b_base, "POST", {(0, "BUY_G"): 1, (0, "SHIP_G"): 1}, {}, scenario="NR", protection={})
    else:
        with pytest.raises(InputError, match="illegal start"):
            replay(b_base, "PRE", {(0, "BUY_G"): 1}, {})


def test_case_b_210_legal_terminal_combinations_and_budget(b_base):
    endstates = (("U", "G"), ("T", "G"), ("T", "M_A"), ("T", "M_B"), ("O", "M_A"), ("O", "M_B"))
    fees = (Fraction(19, 16), Fraction(11, 8), Fraction(29, 16), Fraction(29, 16), Fraction(2), Fraction(2))
    costs = []
    for v in product(range(5), repeat=6):
        if sum(v) > 4:
            continue
        prep = replay(b_base, "PRE", b_prep(*v), {})
        assert prep.terminal == {x: q for x, q in zip(endstates, v) if q}
        assert prep.prep_cost == sum(x * q for x, q in zip(fees, v)) <= 8
        costs.append(prep.prep_cost)
    assert len(costs) == 210 and max(costs) == 8
    with pytest.raises(InputError, match="budget exceeded"):
        replay(replace(b_base, budget=Fraction(799, 100)), "PRE", b_prep(0, 0, 0, 0, 4, 0), {})


def test_case_b_partial_companion_and_bto_disallow_fake_delivery(b_base):
    prep = {("O", "M_B"): 1}
    with pytest.raises(InputError, match="insufficient stock"):
        replay(b_base, "POST", {(0, "ASSEMBLE_A"): 1}, {}, scenario="NR", protection=prep)
    with pytest.raises(InputError, match="overdelivery"):
        replay(b_base, "POST", {}, {(2, "ORDER_B"): 1}, scenario="NR", protection=prep)


def test_fixed_share_mask_and_case_b_nonbinding_cap(cases, b_base):
    b = cases[1]
    row = selected(b, policy_comparison="FIXED_SHARE", fixed_shared_count=2, post_process=4)
    inst = compile_instance(b, row, "OPEN")
    assert replay(inst, "PRE", b_prep(0, 2, 2, 0, 0, 0), {}).terminal == {("T", "G"): 2, ("T", "M_A"): 2}
    with pytest.raises(InputError, match="fixed shared"):
        replay(inst, "PRE", b_prep(0, 1, 3, 0, 0, 0), {})
    with pytest.raises(InputError, match="scoped to OPEN"):
        compile_instance(b, row, "P1")
    assert b_base.pre_totals["BUY"] + b_base.post_totals["BUY"] == 12
    h = sum(lot.quantity for lot in b_base.opening_lots)
    assert set(b_base.state_caps.values()) == {24} and set(b_base.node_caps.values()) == {25}
    assert 12 < 24 and h + 12 < 25


def test_restricted_witness_all_policy_sets_and_physical_response(cases, b_base):
    b = cases[1]
    witness = b.data["restricted_analytic_witness"]
    assert witness["W"] == 4 and b.data["legacy"]["W"] == 2
    use = {(g, a, m) for g, a, m in product(range(5), repeat=3) if g + a + m <= 4}
    baseline_caps = b_base.post_nominal_caps
    winners = []
    for row in witness["panels"]:
        k = row["k"]
        scenarios = {}
        for name, overlay in row["post_capacity_replacements_by_product_availability"].items():
            caps = {**baseline_caps, **{r: tuple(p) for r, p in overlay.items()}}
            scenarios[name] = Scenario(name, fingerprint(caps), (), caps)
        inst = replace(b_base, scenarios=scenarios, post_totals={"BUY": 0})
        score = {}
        for g, a, m in sorted(use):
            pre = b_prep(0, g, a, m, 0, 0)
            responses = {}
            for part, ready in (("A", a), ("B", m)):
                converted = min(g, k, 4 - ready)
                starts = {(0, "MAKE_"+part): converted, (0, "SHIP_"+part): ready,
                          (1, "SHIP_"+part): converted, (2, "ASSEMBLE_"+part): ready + converted}
                responses[part] = (starts, {(2, "ORDER_"+part): ready + converted})
            worst = joint_objectives(inst, pre, responses)[0][0]
            assert worst == min(4, a + min(g, k), m + min(g, k))
            for name, criterion in (("P1", a + m == 0), ("P2", g == 0), ("P3", g > 0 and a + m > 0)):
                if criterion:
                    score.setdefault(name, {})[(g, a, m)] = worst
        observed = {}
        for name, per_policy in score.items():
            best = max(per_policy.values())
            assert best == row["expected"][name]["worst_on_time"]
            assert {v for v, val in per_policy.items() if val == best} == {
                tuple(v) for v in row["expected"][name]["all_maximum_service_policies"]
            }
            observed[name] = best
        winners.append({name for name, v in observed.items() if v == max(observed.values())})
    assert winners == [{"P2"}, {"P2", "P3"}, {"P3"}, {"P1", "P3"}, {"P1"}]


def test_joint_recourse_requires_each_scenario_to_pass_both_locks(b_base):
    prep = b_prep(0, 0, 0, 0, 1, 1)

    def response(schedule):
        return ({(day, "ASSEMBLE_"+part): 1 for part, day in schedule},
                {(day, "ORDER_"+part): 1 for part, day in schedule})

    responses = {s: response([("A", 2), ("B", 2)]) for s in b_base.scenarios}
    responses["BUY_RISK"] = response([("A", 3), ("B", 3)])
    responses["PROC_RISK"] = response([("A", 2)])
    value, traces = joint_objectives(b_base, prep, responses)
    assert value == (0, 42, Fraction(4))
    assert traces["BUY_RISK"].on_time == 0 and traces["PROC_RISK"].backlog_vehicle_days == 42
    assert traces["NR"].on_time == 2 and traces["NR"].backlog_vehicle_days == 36
    with pytest.raises(InputError, match="BUY_RISK: first objective lock"):
        joint_objectives(b_base, prep, responses, on_time_floor=1)
    with pytest.raises(InputError, match="PROC_RISK: second objective lock"):
        joint_objectives(b_base, prep, responses, on_time_floor=0, backlog_ceiling=41)
    with pytest.raises(InputError, match="lock requires"):
        joint_objectives(b_base, prep, responses, backlog_ceiling=42)
    with pytest.raises(InputError, match="incomplete or foreign"):
        joint_objectives(b_base, prep, {"NR": responses["NR"]})


def test_b_release_and_terminal_backlog_are_day_indexed(cases, b_base):
    b = cases[1]
    tight = compile_instance(b, selected(b, due=4, release="R1_L1"), "OPEN")
    with pytest.raises(InputError, match="illegal start"):
        replay(tight, "POST", {(2, "ASSEMBLE_A"): 1}, {}, scenario="NR", protection={("O", "M_A"): 1})
    for day, on_time, bd in [(2, 1, 42), (3, 0, 43), (7, 0, 47)]:
        trace = replay(b_base, "POST", {(day, "ASSEMBLE_A"): 1}, {(day, "ORDER_A"): 1},
                       scenario="NR", protection={("O", "M_A"): 1})
        assert (trace.on_time, trace.backlog_vehicle_days, trace.terminal_unfilled) == (on_time, bd, 7)

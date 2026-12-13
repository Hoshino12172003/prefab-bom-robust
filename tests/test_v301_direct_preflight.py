"""Read-only provenance and hand-certificate checks for the Direct planning artifacts."""
from collections import Counter, defaultdict
from dataclasses import replace
import csv
import json
from fractions import Fraction

import pytest

from prefab_v301 import compile_instance, load_candidate
from prefab_v301.adapter import ROOT, digest
from prefab_v301.direct_preflight import (
    case_b_fixtures,
    make_manifest,
    mathematical_body,
    reference_fixture,
    run_identity,
    semantic_hash,
)


@pytest.fixture(scope="module")
def source():
    return load_candidate("A"), load_candidate("B")


@pytest.fixture(scope="module")
def manifest():
    return json.loads((ROOT / "experiments/configs/v301_direct_validation_manifest.json").read_bytes())


def test_all_historical_ids_and_partition(source, manifest):
    with (ROOT / "data/V3.0.1_experiment_id_aliases.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    by_case = defaultdict(list)
    for r in rows:
        by_case[r["case"]].append(r)
        assert len(r["canonical_input_sha256"]) == len(r["math_sha256"]) == 64
        assert r["canonical_config_id"].endswith(r["canonical_input_sha256"])
        assert r["seed"] == "UNSPECIFIED"
    for c, (n, aliases, settings, math) in zip(source, [(89, 39, 80, 80), (80, 36, 77, 73)]):
        expected = {id: e["experiment_id"] for e in c.data["experiments"]
                    for id in [e["experiment_id"], *e["aliases"]]}
        by_id = {r["historical_id"]: r for r in by_case[c.case]}
        declared = [r for r in by_id.values() if r["historical_role"] == "DECLARED"]
        assert len(declared) == n
        assert len(by_id) == len(by_case[c.case]) == n + aliases
        assert {id: r["declared_experiment_id"] for id, r in by_id.items()} == expected
        assert all(r["source_config_sha256"] == c.input_sha256 for r in by_id.values())
        assert len({r["settings_sha256"] for r in declared}) == settings
        assert len({r["math_sha256"] for r in declared}) == len({r["canonical_config_id"] for r in declared}) == math
        assert manifest["full_candidate_config_statistics"][c.case]["unique_canonical_configs"] == math
        for r in by_id.values():
            assert by_id[r["reference_declared_id"]]["canonical_config_id"] == r["canonical_config_id"]
    for a, b in [("BASE", "OF.release.3"), ("OF.risk_availability.4", "OF.g_evt.1"),
                 ("OF.due.1", "INT.RELEASE_DUE.4"), ("OF.due.1", "INT.RELEASE_DUE.7")]:
        aa, bb = ({r["historical_id"]: r for r in by_case["B"]}[id] for id in (a, b))
        assert aa["settings_sha256"] != bb["settings_sha256"]
        assert aa["math_sha256"] == bb["math_sha256"]


def test_numeric_types_and_seed_identity_are_separate():
    assert semantic_hash({"x": 1}) == semantic_hash({"x": 1.0}) == semantic_hash({"x": Fraction(1, 1)})
    assert semantic_hash({"x": .125}) == semantic_hash({"x": Fraction(1, 8)})
    assert len({semantic_hash({"x": a}) for a in (1, "1", True, None)}) == 4
    same_math = "x" * 64
    provenance = "y" * 64
    assert len({run_identity(same_math, provenance, {"seed": seed}) for seed in (0, 1, None)}) == 3


def test_genuine_inputs_change_mathematical_hash(source):
    _, b = source
    inst = compile_instance(b, "BASE", "OPEN")
    base = semantic_hash(mathematical_body(inst))
    s = inst.scenarios["NR"]
    changed = replace(s, post_caps={**s.post_caps, "BUY": (1, *s.post_caps["BUY"][1:])})
    first = inst.orders["ORDER_A"]
    changes = [
        replace(inst, budget=inst.budget + Fraction(1, 16)),
        replace(inst, pre_caps={**inst.pre_caps, "PROC": (3, *inst.pre_caps["PROC"][1:])}),
        replace(inst, scenarios={**inst.scenarios, "NR": changed}),
        replace(inst, orders={**inst.orders, "ORDER_A": replace(first, release=1)}),
        replace(inst, objectives=tuple(reversed(inst.objectives))),
        compile_instance(b, "BASE", "P1"),
    ]
    assert all(semantic_hash(mathematical_body(i)) != base for i in changes)
    same_trace_new_name = replace(s, id="nominal-display-name", events=("unmodeled label",))
    labeled = replace(inst, experiment_id="ignored label", scenarios={**inst.scenarios, "NR": same_trace_new_name})
    assert semantic_hash(mathematical_body(labeled)) == base


def test_manifest_hashes_limits_and_authorization(source, manifest):
    assert manifest == make_manifest(source, manifest["full_candidate_config_statistics"])
    assert manifest["execution_authorized"] is False
    assert manifest["case_a_solver_calls_planned"] == 0
    assert manifest["source_identities"]["case_a_config_sha256"] == digest((ROOT / "experiments/configs/v301_caseA_parameter_scenarios_v1.json").read_bytes())
    assert manifest["observed"] == dict(gurobi_initializations=0, optimize_calls=0, requested_tasks_executed=0)
    calls = manifest["calls"]
    assert len(calls) == len({e["call_id"] for e in calls}) == len({e["call_sha256"] for e in calls}) == 18
    assert Counter(e["gate"] for e in calls) == {"G1_CLOCK_INVARIANT": 6, "G2_CLOCK_DIAGNOSTIC": 12}
    for row in manifest["fixtures"]:
        assert semantic_hash(row["full_input"]) == row["math_sha256"]
        assert semantic_hash(row["analytic_reference"]) == row["reference_sha256"]
    for row in calls:
        i = row["stage"]
        assert row["execution_authorized"] is False
        assert set(row["locks"]) == {str(j) for j in range(1, i)}
        assert row["attainment_requires_prior_certificates"] == (
            f"{row['fixture_id']}-L{i-1}" if i > 1 else None
        )


def explicit_witness(f, starts, pre, stock, caps, deliveries):
    """Independently replay the manifest's certificates with the prescribed counter event."""
    days = f["pre_days"] if pre else f["post_days"]
    acts = {r["id"]: r for r in f["activity_rows"]}
    arrivals = defaultdict(Counter)
    entered = Counter()
    volume = Counter()
    costs = Fraction()
    byday = defaultdict(list)
    for t, aid, q in starts:
        assert t in days and type(q) is int and q > 0
        a = acts[aid]
        fin = t + a["lead"]
        assert fin <= (0 if pre else days[-1])
        assert aid in f["pre_activity_ids"] if pre else True
        byday[t].append((a, q))
        for r, coef in a["usage"].items():
            lag = f["materialized_purchase_charge_offset"] if r == "BUY" else 0
            date = t + lag
            entered[r, date] += coef * q
            volume[r] += coef * q
        if pre:
            costs += Fraction(str(a["prep_incremental_cost"])) * q
    for (r, day), q in entered.items():
        if pre and r == "BUY" and f["materialized_purchase_charge_offset"] == 1:
            idx = f["pre_buy_receipt_days"].index("0-" if day == 0 else day)
            assert q <= f["pre_buy_receipt_capacity"][idx]
        else:
            assert q <= caps[r][days.index(day)]
    assert volume["BUY"] <= f["pre_total_purchase" if pre else "post_total_purchase"]
    orders = {o["id"]: o for o in f["orders"]}
    ot = bd = 0
    undelivered = {o: 1 for o in orders}
    for t in [*days, 0] if pre else days:
        stock.update(arrivals[t])
        for a, q in sorted(byday[t], key=lambda a: a[0]["lead"] != 0):
            for n, k, x in a["inputs"]:
                assert stock[n, k] >= q * x
                stock[n, k] -= q * x
            output = stock if a["lead"] == 0 else arrivals[t + a["lead"]]
            for n, k, x in a["outputs"]:
                output[n, k] += q * x
        if pre:
            if t < 0:
                costs += f["holding_cost"] * stock.total()
        else:
            for o, date in deliveries.items():
                if date == t:
                    state = tuple(orders[o]["delivery_state"])
                    assert stock[state] >= 1 and undelivered[o] == 1
                    stock[state] -= 1
                    undelivered[o] = 0
                    ot += int(t <= orders[o]["due"])
            bd += sum(q for o, q in undelivered.items() if orders[o]["due"] <= t)
    if pre:
        assert costs <= f["pre_budget"]
        assert set(+stock) <= {tuple(x) for x in f["protection_terminal"]}
    return +stock, costs, ot, bd


def test_supplied_stage_optima_are_physically_attained(source):
    for f in case_b_fixtures(source[1]):
        ref = reference_fixture(f)
        protected, c, _, _ = explicit_witness(f, ref["attaining_pre_starts"], True, Counter(),
                                                f["pre_start_capacity"], {})
        assert c == ref["z3"]
        vals = []
        for sc, witness in ref["attaining_scenario_ledger"].items():
            stock = protected.copy()
            stock.update({(n, p): q for n, p, q in f["normal_opening"]})
            _, post_cost, ot, bd = explicit_witness(f, witness["post_starts"], False, stock,
                                                  f["post_caps"][sc], witness["deliveries"])
            assert post_cost == 0
            vals.append((ot, bd))
        assert min(v[0] for v in vals) == ref["z1"]
        assert max(v[1] for v in vals) == ref["z2"]


def test_ineligible_day_zero_slot_and_incomparable_order_clocks(source):
    items = case_b_fixtures(source[1])
    receipt = next(f for f in items if f["fixture_id"] == "B_BUY_BOUNDARY_RECEIPT")
    with pytest.raises(AssertionError):
        explicit_witness(receipt, [[-1, "BUY_G", 1]], True, Counter(), receipt["pre_start_capacity"], {})
    assert reference_fixture(receipt)["starts_reviewed"] == [
        {"start": -2, "arrival": -1, "quota": 1, "cost": Fraction(17, 16)},
        {"start": -1, "arrival": "0-", "quota": 0, "cost": Fraction(1)},
    ]
    # Same order s=1, finish=2. Both strict directions occur for positive lead.
    for caps, expected in [([0, 0, 1], (False, True)), ([0, 1, 0], (True, False))]:
        assert tuple(caps[1 + lag] > 0 for lag in (0, 1)) == expected

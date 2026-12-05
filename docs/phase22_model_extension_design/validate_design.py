"""Solver-free design checks; never import runners or any optimizer package."""
import ast
import csv
import json
import sys
import types
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    target = OUT / "design_static_checks.json"
    assert not target.exists(), "Refuse overwrite of completed design check"
    checks = []

    def check(name, condition):
        assert condition, name
        checks.append(dict(name=name, result="PASS"))

    def simulate(u, p, f, horizon=22):
        assert all(-horizon <= s < 0 and s + 20 <= 0 for s in u)
        assert all(-horizon <= s < 0 for s in (*p, *f))
        c = t1 = o = 0
        for s in range(-horizon, 1):
            c += u.get(s - 20, 0) - p.get(s, 0)
            t1 += p.get(s - 1, 0) - f.get(s, 0)
            o += f.get(s - 1, 0)
            assert min(c, t1, o) >= 0, "Consumption before actual arrival"
        return c, t1, o

    check("lead20_purchase_arrives_as_component_at_zero",
          simulate({-20: 1}, {}, {}) == (1, 0, 0))
    check("lead21_chain_reaches_T1_not_OEM",
          simulate({-21: 1}, {-1: 1}, {}) == (0, 1, 0))
    check("lead22_complete_chain_reaches_OEM",
          simulate({-22: 1}, {-2: 1}, {-1: 1}) == (0, 0, 1))
    for name, args in [
        ("reject_same_period_production_and_transport_credit", ({-21: 1}, {-1: 1}, {-1: 1})),
        ("reject_production_before_component_arrival", ({-20: 1}, {-1: 1}, {})),
        ("reject_cross_tau_procurement", ({-19: 1}, {}, {})),
    ]:
        rejected = False
        try:
            simulate(*args)
        except AssertionError:
            rejected = True
        check(name, rejected)

    u, p, f = {-22: 3}, {-2: 2}, {-1: 1}
    c, t1, o = simulate(u, p, f)
    check("three_terminal_forms_conserve_all_purchases",
          (c, t1, o) == (1, 1, 1) and sum(u.values()) == c+t1+o
          and sum(p.values()) == t1+o and sum(f.values()) == o)
    check("BOM_10_6_4_component_conservation",
          all(b*sum(u.values()) == b*c+b*sum(p.values()) for b in (10, 6, 4)))
    inventory_periods = tuple(sum(q for r, q in schedule.items() for s in range(-22, 0)
                                 if r <= s < r+lead)
                              for schedule, lead in ((u, 20), (p, 1), (f, 1)))
    check("pipeline_carrying_units_include_20_1_1_occupancy", inventory_periods == (60, 2, 1))
    r = F(27, 19)
    flow_cost = sum(u.values())+(r-1)*sum(p.values())+r*F(1, 10)*sum(f.values())
    state_cost = c+r*t1+r*F(11, 10)*o
    check("flow_vs_endpoint_cost_bridge_is_algebra_not_new_calibration", flow_cost == state_cost)

    def permits(x, v, flags):
        if not sum(flags):
            return False
        for j in range(3):
            left, right = flags[2*j:2*j+2]
            if (v[j] == 0 and left) or (v[j] == 2 and right):
                return False
            if not (x[j] <= v[j]-1+(3-v[j])*(1-left)
                    and x[j] >= v[j]+1-(v[j]+1)*(1-right)):
                return False
        return True

    for v in ((1, 1, 1), (0, 0, 0), (2, 2, 2), (1, 0, 2)):
        check("projected_no_good_exactly_excludes_"+str(v),
              all(any(permits(x, v, flags) for flags in product((0, 1), repeat=6)) == (x != v)
                  for x in product(range(3), repeat=3)))

    # Re-evaluate only the two archived witnesses; no cover search or optimization.
    design_path = ROOT / "artifacts/v25_phase22_20261110_222857/design.py"
    spec = json.loads((ROOT / "artifacts/v25_phase20_20261110_203851/prospective_manifest.json")
                      .read_text(encoding="utf-8"))
    module = types.ModuleType("phase22_extension_pure_reference")
    sys.modules[module.__name__] = module
    module.__dict__.update(F=F, dataclass=dataclass, np=np, ONE=F(1), WINDOW=14, TOTAL=3003,
                           RAW=((294,)*14,)*2,
                           DEMAND=tuple(spec["due_counts"][str(t)] for t in range(1, 15)))
    selected = {"Profile", "service_terms", "fixed_service"}
    tree = ast.parse(design_path.read_text(encoding="utf-8"))
    pure = ast.Module(body=[n for n in tree.body
                           if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in selected],
                      type_ignores=[])
    exec(compile(pure, str(design_path)+" [pure definitions only]", "exec"), module.__dict__)
    profile = module.Profile("L1_S1_LONG_ABRUPT", (F(1, 4), F(0), F(0)), 11, "ABRUPT", "CORE")
    a, b = (304, 1, 0), (304, 0, 1)
    check("archived_witness_equality_and_lex_mismatch",
          module.fixed_service(profile, a) == module.fixed_service(profile, b) == 280
          and a[0]+r*(a[1]+a[2]) == b[0]+r*(b[1]+b[2]) == F(5803, 19) and b < a)
    check("no_new_cost_values_assigned",
          all(v["proposed_value"] == "NULL_NOT_ASSIGNED"
              for v in rows(OUT / "cost_and_budget_reformulation.csv")))

    # Original ZIP and XLSB are read for hashing only, not modified or redownloaded.
    source = json.loads((ROOT / "docs/phase22_model_audit/source_readonly_checks.json")
                        .read_text(encoding="utf-8"))
    actual = {}
    for name in source["source_paths"]:
        path = Path(name)
        key = "source_zip_sha256" if path.suffix.lower() == ".zip" else "source_xlsb_sha256"
        actual[key] = digest(path)
        check("live_"+key, actual[key] == source[key])
    base_path = OUT / "baseline_verification.json"
    baseline = json.loads(base_path.read_text(encoding="utf-8"))
    baseline.update(actual)
    base_path.write_text(json.dumps(baseline, ensure_ascii=False, indent=2), encoding="utf-8")
    protected = rows(OUT / "protected_input_sha256.csv")
    check("all_1507_existing_inputs_and_previous_audit_unchanged",
          len(protected) == 1507 and all(digest(ROOT/v["path"]) == v["sha256"] for v in protected))
    required = ("model_extension_design.md", "pre_disruption_decision_variables.csv",
                "pre_disruption_state_transition_equations.md", "cost_and_budget_reformulation.csv",
                "multiple_optima_resolution_design.md", "ccg_extension_impact.md",
                "model_route_comparison.csv", "data_gap_register.csv", "model_extension_decision.json")
    check("nine_required_outputs_present", all((OUT/name).is_file() for name in required))
    check("no_solver_package_imported", "gurobipy" not in sys.modules)
    decision_path = OUT / "model_extension_decision.json"
    decision = json.loads(decision_path.read_text(encoding="utf-8"))
    decision["baseline"] = baseline
    decision["static_check_count"] = len(checks)
    decision_path.write_text(json.dumps(decision, ensure_ascii=False, indent=2), encoding="utf-8")
    result = dict(checks=checks, passed=len(checks), failed=0, protected_files=len(protected),
                  fixed_archived_policy_values_replayed=2, full_policy_enumerations=0,
                  formal_model_modifications=0, previous_audit_modifications=0,
                  Gurobi_imports=0, Gurobi_calls=0, optimize_calls=0, ML_fits=0)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(dict(passed=len(checks), failed=0, Gurobi_calls=0, optimize_calls=0,
                         protected_files_unchanged=len(protected))))


if __name__ == "__main__":
    main()

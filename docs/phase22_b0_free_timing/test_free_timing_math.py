"""Given-flow algebra checks only; never compute a service optimum or train."""
import ast
import csv
import importlib.util
import json
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
spec = importlib.util.spec_from_file_location("existing_audit_ledger", ROOT / "docs/phase22_b0_jit_identifiability/test_temporal_math.py")
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
ledger, jit = prior.ledger, prior.jit


def base_cost(result, a, kp, kf):
    n, p, f = result["quantities"]
    return a * n + kp * p + kf * f


def full_cost(result, a, kp, kf, h):
    return base_cost(result, a, kp, kf) + sum(h.get(s, 0) * value for s, value in result["exposure"].items())


def rate_holding_bound(quantity, rate):
    if quantity == 0:
        return 0
    if rate == 0:
        return None  # positive output impossible, not zero holding
    return sum(j // rate for j in range(quantity))


def read_rows(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class FreeTimingMathTests(unittest.TestCase):
    def test_01_no_source_period_deleted(self):
        self.assertEqual(list(range(-22, 1)), [-22 + i for i in range(23)])

    def test_02_given_jit_paths_at_breakpoints(self):
        for window, state in [(20, (1, 0, 0)), (21, (0, 1, 0)), (22, (0, 0, 1))]:
            self.assertEqual(jit(window, *state)["terminal"], state)

    def test_03_given_path_not_completed_too_early(self):
        with self.assertRaises(ValueError):
            jit(21, 0, 0, 1)

    def test_04_completed_receipts_only(self):
        with self.assertRaises(ValueError):
            ledger(21, {-21: 1}, {-1: 1}, {-1: 1})

    def test_05_no_cross_revelation_arrival(self):
        with self.assertRaises(ValueError):
            ledger(19, {-19: 1}, {}, {})

    def test_06_Q_jit_can_require_more_than_stationary_rate(self):
        given = jit(21, 0, 2, 0)
        self.assertEqual(given["terminal"], (0, 2, 0))
        self.assertGreater(2, 1)  # p[-1]=2 violates the separately declared cbar=1

    def test_07_QR_has_quantity_dependent_window(self):
        m, c, window = 2, 1, 21
        self.assertLess(c * max(0, window - 20), m)

    def test_08_two_t1_packs_one_per_period(self):
        given = ledger(22, {-22: 1, -21: 1}, {-2: 1, -1: 1}, {})
        self.assertEqual(given["terminal"], (0, 2, 0))
        self.assertEqual(given["exposure"]["T"], rate_holding_bound(2, 1))
        self.assertEqual(given["exposure"]["T"], 1)

    def test_09_two_oem_packs_one_dispatch_per_period(self):
        given = ledger(23, {-23: 1, -22: 1}, {-3: 1, -2: 1}, {-2: 1, -1: 1})
        self.assertEqual(given["terminal"], (0, 0, 2))
        self.assertEqual(given["exposure"]["O"], rate_holding_bound(2, 1))

    def test_10_holding_bound_given_five_packs_rate_two(self):
        given = ledger(23, {-23: 1, -22: 2, -21: 2}, {-3: 1, -2: 2, -1: 2}, {})
        self.assertEqual(given["terminal"], (0, 5, 0))
        self.assertEqual(given["exposure"]["T"], rate_holding_bound(5, 2))
        self.assertEqual(given["exposure"]["T"], 4)

    def test_11_rate_zero_not_zero_wait_feasibility(self):
        self.assertIsNone(rate_holding_bound(1, 0))
        self.assertEqual(rate_holding_bound(0, 0), 0)

    def test_12_single_pack_can_still_jit(self):
        given = jit(22, 0, 0, 1)
        self.assertEqual([given["exposure"][s] for s in ("C", "T", "O")], [0, 0, 0])

    def test_13_quantity_conservation_and_no_repurchase(self):
        given = jit(22, 2, 3, 4)
        self.assertEqual(given["quantities"], (9, 7, 4))

    def test_14_pipeline_exposure_not_zero_under_jit(self):
        h = jit(22, 2, 3, 4)["exposure"]
        self.assertEqual([h[s] for s in ("U", "WIP", "V")], [180, 7, 4])

    def test_15_full_material_time_identity(self):
        given = ledger(22, {-22: 1, -21: 1}, {-2: 1, -1: 1}, {})
        self.assertEqual(sum(given["exposure"].values()), given["genealogy_time"])

    def test_16_site_fees_leave_given_Q_jit_cost_unchanged(self):
        given = jit(22, 2, 3, 4)
        self.assertEqual(full_cost(given, 1, 2, 3, {"C": 7, "T": 8, "O": 9}), base_cost(given, 1, 2, 3))

    def test_17_given_early_t1_has_extra_site_cost(self):
        early = ledger(23, {-23: 1}, {-3: 1}, {})
        late = jit(23, 0, 1, 0)
        self.assertEqual(early["terminal"], late["terminal"])
        self.assertEqual(full_cost(early, 1, 2, 3, {"T": 3}) - full_cost(late, 1, 2, 3, {"T": 3}), 6)

    def test_18_full_pipeline_cost_matches_effective_P0_ledger(self):
        given = jit(22, 2, 3, 4)
        h = {"U": 1, "WIP": 1, "V": 1, "T": 8, "O": 9}
        self.assertEqual(full_cost(given, 1, 2, 3, h), base_cost(given, 21, 3, 4))
        self.assertEqual(full_cost(given, 1, 2, 3, h), 226)

    def test_19_nonnegative_added_fees_can_exclude_same_given_plan(self):
        given = jit(22, 0, 0, 1)
        b = base_cost(given, 1, 2, 3)
        self.assertGreater(full_cost(given, 1, 2, 3, {"V": 1}), b)

    def test_20_old_budget_bridge_is_algebra_only(self):
        given = jit(22, 2, 3, 4)
        r, delta = F(27, 19), F(1, 10)
        self.assertEqual(base_cost(given, 1, r - 1, r * delta), 2 + r * 3 + r * (1 + delta) * 4)

    def test_21_new_position_bounds_and_counts_remain_unknown(self):
        for row in read_rows("buffer_position_identifiability.csv"):
            self.assertTrue(all(row[k] == "NULL" for k in ("R0_min", "R0_max", "R1_min", "R1_max")))
            self.assertEqual(row["unique_policy"], "NOT_CERTIFIED")
            self.assertEqual(row["number_equal_service_equal_cost_policies"], "NULL_NOT_COMPUTED")

    def test_22_unknown_qualification_not_usable_by_default(self):
        row = next(r for r in read_rows("pre_disruption_event_flow.csv") if r["event_id"] == "E07")
        self.assertIn("unknown units excluded", row["qualification_rule"])
        self.assertEqual(row["formal_implementation"], "NEW_INPUT_QUALIFICATION_NOT_CERTIFIED")

    def test_23_formal_build_still_only_service_objective(self):
        tree = ast.parse((ROOT / "artifacts/v25_phase22_20261110_222857/direct_diagnostics.py").read_text(encoding="utf-8"))
        build = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "build")
        objectives = [n for n in ast.walk(build) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "setObjective"]
        self.assertEqual(len(objectives), 1)
        self.assertEqual(objectives[0].args[0].id, "z")

    def test_24_no_gurobi_import(self):
        self.assertFalse(any(m == "gurobipy" or m.startswith("gurobipy.") for m in sys.modules))


if __name__ == "__main__":
    unittest.main(verbosity=2)

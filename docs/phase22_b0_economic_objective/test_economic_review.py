"""Solver-free provenance, accounting identities, and admission checks.

Arithmetic witnesses are not scenario experiments or calibrated cost inputs.
"""
import ast
import csv
import json
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
FROZEN = ROOT / "artifacts/v25_phase22_20261110_222857"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class EconomicReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger = rows(OUT / "economic_cost_ledger.csv")
        cls.by_id = {r["parameter_id"]: r for r in cls.ledger}
        cls.raw = json.loads((OUT / "raw_economic_source_checks.json").read_text(encoding="utf-8"))
        cls.baseline = json.loads((OUT / "baseline_identity.json").read_text(encoding="utf-8"))
        cls.decision = json.loads((OUT / "economic_objective_decision.json").read_text(encoding="utf-8"))

    def test_01_formal_identity_is_phase22_not_v3(self):
        self.assertEqual(self.baseline["HEAD"], "02143f46cab6e6a173a0f495e21b20d21311096f")
        self.assertTrue(self.baseline["frozen_baseline"].endswith("v25_phase22_20261110_222857"))
        self.assertFalse(self.baseline["cross_version_inputs_used"])

    def test_02_all_original_sheet_headers_audited(self):
        data = rows(OUT / "raw_workbook_cost_field_audit.csv")
        self.assertEqual(len(data), 12)
        self.assertEqual(len({r["sheet"] for r in data}), 12)
        self.assertTrue(all(r["explicit_financial_fields"] == "NONE" for r in data))
        self.assertEqual(sum(int(r["cost_observations"]) for r in data), 0)

    def test_03_original_operations_are_not_assumed_prices(self):
        self.assertEqual(len(self.raw["operations_records"]), 15)
        self.assertEqual({r[-2] for r in self.raw["operations_records"]}, {0})
        self.assertFalse(self.raw["alpha_beta_used_as_price"])
        self.assertTrue(self.raw["code_uses_beta_as_operation_filter"])

    def test_04_bill_of_material_is_kit_not_single_cell(self):
        self.assertEqual([r[1] for r in self.baseline["battery_bom"]], [10, 6, 4])
        self.assertEqual(sum(r[1] for r in self.baseline["battery_bom"]), 20)
        self.assertEqual(self.baseline["lead_periods"], [20, 1, 1])
        self.assertEqual(self.baseline["bev_vins"], 3003)

    def test_05_existing_stock_is_not_a_purchase_observation(self):
        self.assertEqual(self.raw["raw_stock"]["component_kit_equivalent"], ["93"] * 3)
        self.assertEqual(self.raw["raw_stock"]["OEM_Pack_quantity"], 52)
        self.assertEqual(self.raw["raw_stock"]["ownership_and_payment_date"], "NULL")
        for key in ("RAW_C_STOCK", "RAW_O_STOCK"):
            self.assertEqual(self.by_id[key]["economic_role"], "PHYSICAL_REFERENCE")
            self.assertEqual(self.by_id[key]["can_enter_current_real_economic_budget"], "False")

    def test_06_ledger_ids_are_unique(self):
        self.assertEqual(len(self.by_id), len(self.ledger))

    def test_07_all_nine_cost_categories_traced(self):
        for prefix in ("A_", "B_", "C_", "D_", "E_", "F_", "G_", "H_", "I_"):
            self.assertTrue(any(r["parameter_id"].startswith(prefix) for r in self.ledger), prefix)
        self.assertTrue(all(r["original_source"] and r["sheet_or_locator"] for r in self.ledger))

    def test_08_missing_current_costs_are_literal_null(self):
        core = [r for r in self.ledger if r["economic_role"] == "COST_PARAMETER" and r["classification"] == "NULL"]
        self.assertGreaterEqual(len(core), 18)
        self.assertTrue(all(r["value"] == "NULL" for r in core))
        self.assertTrue(all(r["actual_observation"] == "False" for r in core))
        self.assertFalse(self.decision["unknown_costs_are_zero"])

    def test_09_no_real_budget_coefficient_fabricated(self):
        self.assertEqual(self.decision["current_case_observed_monetary_coefficients"], 0)
        self.assertTrue(all(r["can_enter_current_real_economic_budget"] == "False" for r in self.ledger))

    def test_10_allowed_provenance_classes_only(self):
        self.assertTrue({r["classification"] for r in self.ledger}.issubset(
            {"OBSERVED", "DERIVED", "PROXY", "SCENARIO_ASSUMPTION", "NULL"}))

    def test_11_reference_publication_is_not_transaction_year(self):
        self.assertTrue(all(r["transaction_price_base_year"] == "NULL" for r in self.ledger))
        self.assertTrue(self.decision["source_publication_year_is_not_price_base_year"])

    def test_12_old_ratio_is_exact_proxy_not_incremental_fee(self):
        self.assertEqual(F(108, 76), F(self.by_id["LEGACY_R"]["value"]))
        self.assertEqual(self.by_id["LEGACY_R"]["classification"], "PROXY")
        self.assertEqual(self.by_id["C_kP"]["value"], "NULL")

    def test_13_old_budget_tracks_price_and_demand_scale(self):
        for r in rows(FROZEN / "formal_budget_grid.csv"):
            self.assertEqual(F(r["B_baseline"]), F(27, 19) * int(r["K"]))
            self.assertEqual(int(r["K"]), -(-3003 * int(r["days"]) // 14))
        self.assertNotEqual(F(27, 19) * 215, F(13, 10) * 215)

    def test_14_single_acquisition_cost_identity(self):
        # Algebra over existing representative coordinates; no service evaluation.
        r, delta = F(27, 19), F(1, 10)
        for c, t, o in ((304, 1, 0), (304, 0, 1), (0, 0, 1)):
            n, p, f = c + t + o, t + o, o
            self.assertEqual(n + (r - 1) * p + r * delta * f, c + r * t + r * (1 + delta) * o)

    def test_15_pack_total_plus_material_would_double_count(self):
        r = F(27, 19)
        correct = 1 + (r - 1)
        incorrect = 1 + r
        self.assertEqual(correct, r)
        self.assertEqual(incorrect - correct, 1)

    def test_16_state_lineage_time_is_disjoint(self):
        # One physical unit follows the supplied 20+1+1 path, not a solved plan.
        states = ["U" if t < -2 else "W" if t < -1 else "V" for t in range(-22, 0)]
        self.assertEqual(len(states), 22)
        self.assertEqual(states.count("U"), 20)
        self.assertEqual(states.count("W"), 1)
        self.assertEqual(states.count("V"), 1)
        self.assertEqual(sum(states.count(n) for n in ("C", "T", "O")), 0)
        self.assertEqual(states[-1], "V")  # Not yet available at OEM before arrival.

    def test_17_terminal_zero_duration_not_extra_holding_period(self):
        self.assertEqual(sum(1 for t in range(-22, 0) if t >= 0), 0)
        self.assertEqual([F(self.by_id[k]["value"]) for k in ("HU_FACTOR", "HW_FACTOR", "HV_FACTOR")], [20, 1, 1])

    def test_18_pipeline_coefficients_cannot_separate_capital_from_rate(self):
        # Exact symbolic-coefficient identity checked on two arbitrary vectors.
        # These arithmetic values are neither enterprise nor scenario parameters.
        for n, p, f in ((1, 0, 0), (3, 2, 1)):
            a, kp, kf, hu, hw, hv = map(F, (1, 2, 3, 4, 5, 6))
            expanded = a*n + kp*p + kf*f + hu*20*n + hw*p + hv*f
            self.assertEqual(expanded, (a+20*hu)*n+(kp+hw)*p+(kf+hv)*f)

    def test_19_wacc_not_paid_financing(self):
        self.assertEqual(self.decision["WACC_in_actual_expenditure_budget"], "NOT_AUTOMATICALLY_ALLOWED")
        self.assertEqual(self.by_id["G_hW"]["value"], "NULL")

    def test_20_working_capital_stock_ratio_not_holding_rate(self):
        self.assertEqual(self.by_id["REF_WC15"]["unit"], "capital/annual_variable_cost")
        self.assertEqual(self.by_id["REF_HOLD3"]["unit"], "1/model_period_unknown_calendar")

    def test_21_formal_direct_objective_remains_single_service(self):
        self.assertEqual(self.raw["formal_objective_calls"], [{"method": "setObjective", "line": 79, "expression": "z"}])
        self.assertFalse(self.raw["formal_solver_lexicographic_objectives"])

    def test_22_lex_representative_issue_not_silently_repaired(self):
        self.assertEqual(self.decision["old_legacy_lex_representative_issue"], "OPEN_I01_NOT_REPAIRED")

    def test_23_current_block_distinct_from_design_choice(self):
        self.assertEqual(self.decision["final_selection"], "BLOCK_NO_CURRENTLY_ADMISSIBLE_A_B_C")
        self.assertEqual(self.decision["conditional_target_objective"], "A")
        self.assertEqual(self.decision["MODEL_IMPLEMENTATION_READINESS"], "BLOCK")

    def test_24_secondary_objective_same_account_not_epsilon(self):
        self.assertEqual(self.decision["RECOMMENDED_SECONDARY_OBJECTIVE"],
                         "MIN_SAME_PREPARATION_EXPENDITURE_AT_CERTIFIED_SERVICE")
        text = (OUT / "lexicographic_objective_review.md").read_text(encoding="utf-8")
        self.assertIn("R1", text)
        self.assertIn("不得用ε加权和", text)

    def test_25_no_solver_ml_or_experiment_execution(self):
        for key in ("gurobi_calls", "gurobi_environment_initializations", "optimize_calls", "ML_fits", "formal_experiments"):
            self.assertEqual(self.decision[key], 0)
        self.assertFalse(self.decision["SOLVER_EXECUTION_AUTHORIZED"])
        self.assertNotIn("gurobipy", sys.modules)
        self.assertNotIn("sklearn", sys.modules)
        for path in OUT.glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
            imports += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
            self.assertFalse(any(i.startswith(("gurobipy", "sklearn")) for i in imports), path)
            self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                                 and n.func.attr in ("optimize", "fit") for n in ast.walk(tree)), path)


if __name__ == "__main__":
    unittest.main(verbosity=2)

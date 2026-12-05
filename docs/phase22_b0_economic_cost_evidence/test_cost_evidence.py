"""Static evidence and dimensional checks only: no optimizer or experiments."""
import ast
import csv
import hashlib
import json
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class CostEvidenceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = rows(OUT / "economic_cost_evidence.csv")
        cls.ev = {r["evidence_id"]: r for r in cls.evidence}
        cls.sources = {r["source_id"]: r for r in rows(OUT / "economic_cost_source_register.csv")}
        cls.ranges = {r["parameter_id"]: r for r in rows(OUT / "economic_parameter_ranges.csv")}
        cls.old = {r["parameter_id"]: r for r in rows(ROOT / "docs/phase22_b0_economic_objective/economic_cost_ledger.csv")}
        cls.decision = json.loads((OUT / "economic_cost_evidence_decision.json").read_text(encoding="utf-8"))
        cls.base = json.loads((OUT / "baseline_reinspection.json").read_text(encoding="utf-8"))

    def test_01_original_36_ids_and_values_preserved(self):
        restored = [r for r in self.evidence if r["legacy_ledger_id"] != "NULL"]
        self.assertEqual(len(restored), 36)
        self.assertEqual({r["legacy_ledger_id"] for r in restored}, set(self.old))
        for row in restored:
            self.assertEqual(row["legacy_original_value"], self.old[row["legacy_ledger_id"]]["value"])

    def test_02_evidence_ids_and_sources_unique(self):
        self.assertEqual(len(self.ev), len(self.evidence))
        self.assertEqual(len(self.sources), 16)
        self.assertTrue(all(r["source_id"] in self.sources for r in self.evidence))

    def test_03_required_source_fields_present(self):
        for row in self.evidence:
            for field in ("original_link", "author_or_institution", "publication_year", "page_or_paragraph", "original_unit", "conversion_formula", "transfer_limitations"):
                self.assertTrue(row[field], (row["evidence_id"], field))

    def test_04_evidence_grades_use_requested_enum(self):
        allowed = {"OBSERVED", "DERIVED", "INDUSTRY_PROXY", "SCENARIO", "NULL"}
        self.assertTrue({r["evidence_grade"] for r in self.evidence} <= allowed)

    def test_05_observed_case_rows_are_only_physical_not_costs(self):
        observed = {r["legacy_ledger_id"] for r in self.evidence if r["evidence_grade"] == "OBSERVED"}
        self.assertEqual(observed, {"RAW_C_STOCK", "RAW_O_STOCK"})
        self.assertEqual(self.decision["observed_case_financial_parameters"], 0)

    def test_06_original_workbook_reloaded(self):
        self.assertEqual(len(self.base["sheets"]), 12)
        self.assertEqual(self.base["sheets"]["BOM"]["rows"], 87059)
        self.assertEqual(self.base["network_nodes"], 12)
        self.assertEqual(self.base["network_arcs"], 11)
        self.assertEqual(self.base["original_ledger_source_hashes_verified"], 36)

    def test_07_original_pdf_hashes_match_retrieval(self):
        log = json.loads((OUT / "source_retrieval_log.json").read_text(encoding="utf-8"))
        log += json.loads((OUT / "additional_retrieval_log.json").read_text(encoding="utf-8"))
        self.assertEqual(len(log), 10)
        for row in log:
            self.assertEqual(row["status"], "PUBLIC_ORIGINAL_PDF_SAVED")
            path = OUT / "sources" / row["raw_file"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), row["pdf_sha256"])
            self.assertEqual(row["text_extraction_exit_code"], 0)

    def test_08_bnef_html_and_figure_provenance(self):
        html = (OUT / "sources/BNEF24.txt").read_text(encoding="utf-8")
        self.assertIn("$115 per kilowatt-hour", html)
        self.assertIn("$97/kWh", html)
        note = json.loads((OUT / "sources/BNEF24_chart.json").read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256((OUT / "sources/BNEF24_chart.jpg").read_bytes()).hexdigest(), note["sha256"])
        self.assertEqual(note["parent"], "BNEF24.html")

    def test_09_same_figure_value_decomposition_not_mixed_bev(self):
        a, total, wedge = [F(self.ev[k]["original_value"]) for k in ("E_CELL24", "E_PACK24", "E_NONCELL24")]
        self.assertEqual(a + wedge, total)
        self.assertEqual((a, total, wedge), (78, 115, 37))
        self.assertNotEqual(total, 97)
        self.assertTrue(all(self.ev[k]["original_price_base_year"] == "2024" for k in ("E_CELL24", "E_PACK24", "E_NONCELL24")))

    def test_10_wedge_not_adopted_as_pure_processing(self):
        self.assertIn("NOT pure processing", self.ev["E_NONCELL24"]["applicable_scope"])
        self.assertEqual(self.ranges["R_KP_CASE"]["middle"], "NULL")
        self.assertFalse(self.decision["price_wedge_not_pure_processing"] is False)

    def test_11_anl24_price_basis_and_wage_scope_read(self):
        text = (OUT / "sources/ANL24.txt").read_text(encoding="utf-8")
        self.assertIn("All costs are reported in 2023", text)
        self.assertIn("Authors’ estimate of average U.S. labor rate", text)
        self.assertIn("$50/hr case was analyzed", text)

    def test_12_cpi_conversion_exact(self):
        factor = F(313689, 304702)
        self.assertEqual(F(self.decision["CPI_ratio_exact"]), factor)
        self.assertAlmostEqual(float(self.ev["E_LABOR_LOW"]["converted_value"]), float(25*factor), places=9)
        self.assertAlmostEqual(float(self.ev["E_LABOR_HIGH"]["converted_value"]), float(50*factor), places=9)

    def test_13_central_bank_fx_orientation(self):
        text = (OUT / "sources/BUND25.txt").read_text(encoding="utf-8")
        self.assertIn("USD 1.0824", text)
        factor = F(10824, 10000)
        self.assertEqual(F(self.ev["E_TRUCK24"]["converted_value"]), F(275,100)*factor)
        self.assertEqual(F(self.ev["E_TONKM24"]["converted_value"]), F(208,1000)*factor)

    def test_14_freight_same_vehicle_and_year_not_cross_fleet_range(self):
        page = (OUT / "sources/KIM26.txt").read_text(encoding="utf-8").split("\f")[7]
        self.assertIn("Trekker + oplegger", page)
        self.assertIn("Overige goederen", page)
        self.assertIn("2,75", page)
        self.assertIn("0,208", page)
        self.assertEqual(self.ranges["R_TRUCK24"]["low"], "NULL")
        self.assertEqual(self.ranges["R_TRUCK24"]["high"], "NULL")

    def test_15_second_life_quote_conditions_rechecked(self):
        text = (OUT / "sources/FRANK24.txt").read_text(encoding="utf-8")
        for fact in ("1000 km", "90 percent", "200 USD/battery pack", "ADR-compliant"):
            self.assertIn(fact, text)
        self.assertEqual(self.ev["L_REF_FREIGHT"]["converted_value"], "NULL")

    def test_16_financing_same_company_same_year_snapshot(self):
        text = (OUT / "sources/CATL25.txt").read_text(encoding="utf-8").split("\f")[438]
        self.assertIn("1.74% to 5.48% per annum", text)
        self.assertIn("2024", text)
        r = self.ranges["R_FIN24"]
        self.assertEqual(F(r["middle"]), (F(r["low"])+F(r["high"]))/2)

    def test_17_midpoints_explicitly_scenarios_not_observed_medians(self):
        for key in ("R_FIN24", "R_WAGE24"):
            self.assertEqual(self.ranges[key]["middle_evidence_grade"], "SCENARIO")
            self.assertIn("not observed median", self.ranges[key]["middle_meaning"])

    def test_18_wacc_and_working_capital_not_all_in_holding(self):
        text = (OUT / "sources/BMW24.txt").read_text(encoding="utf-8")
        self.assertIn("(WACC) for the BMW Group in 2024 was 12%", text)
        self.assertEqual(self.ev["L_REF_WC15"]["original_unit"], "capital/annual_variable_cost")
        self.assertEqual(self.ranges["R_HT"]["middle"], "NULL")

    def test_19_unverified_three_percent_quarantined_not_lost(self):
        r = self.ev["L_REF_HOLD3"]
        self.assertEqual(r["legacy_original_value"], "3%")
        self.assertEqual(r["original_value"], "NULL")
        self.assertEqual(r["evidence_grade"], "NULL")
        self.assertIn("ACCESS403", r["verification_result"])
        self.assertEqual(self.decision["original_reported_3percent_reverified"], False)

    def test_20_unknown_units_block_case_fee_conversion(self):
        self.assertIsNone(self.base["kit_energy_kWh"])
        self.assertIsNone(self.base["source_period_duration_in_days"])
        for key in ("R_A_CASE", "R_KP_CASE", "R_KF_CASE", "R_HC", "R_HT", "R_HO", "R_HW", "R_HV", "R_HU"):
            self.assertEqual([self.ranges[key][n] for n in ("low", "middle", "high")], ["NULL"]*3)

    def test_21_no_numeric_financial_case_imputation(self):
        self.assertTrue(all(r["current_case_model_value"] == "NULL" for r in self.evidence))
        self.assertTrue(all(r["can_enter_current_real_budget"] == "False" for r in self.evidence))
        self.assertEqual(self.decision["NULLs_imputed_as_zero"], 0)

    def test_22_unknown_price_year_not_set_from_publication(self):
        for key in ("L_REF_LABOR", "L_REF_FREIGHT", "L_LEGACY_R"):
            self.assertEqual(self.ev[key]["original_price_base_year"], "NULL")
            self.assertEqual(self.ev[key]["converted_value"], "NULL")

    def test_23_ranges_are_ordered_when_complete(self):
        for r in self.ranges.values():
            if all(r[n] != "NULL" for n in ("low", "middle", "high")):
                self.assertLessEqual(F(r["low"]), F(r["middle"]))
                self.assertLessEqual(F(r["middle"]), F(r["high"]))

    def test_24_budget_design_scenario_and_not_executed(self):
        budgets = rows(OUT / "economic_budget_scenario_design.csv")
        self.assertEqual([F(r["beta"]) for r in budgets], [0, F(1,4), F(1,2), 1, 2])
        self.assertTrue(all(r["evidence_grade"] == "SCENARIO" and r["B_USD_2024"] == "NULL" for r in budgets))
        self.assertTrue(all(r["executable"] == "False" for r in budgets))

    def test_25_objective_not_reselected_and_block_not_hidden(self):
        self.assertTrue(self.decision["objective_A_unchanged"])
        self.assertIn("same preparation", self.decision["secondary_objective"])
        self.assertEqual(self.decision["MODEL_IMPLEMENTATION_READINESS"], "BLOCK")
        self.assertFalse(self.decision["SOLVER_EXECUTION_AUTHORIZED"])

    def test_26_account_matrix_and_pre_post_separation_present(self):
        text = (OUT / "material_state_cost_accounting.md").read_text(encoding="utf-8")
        for token in ("Cell/kit库存C", "Pack加工在制W", "T1 Pack库存T", "运输在途V", "OEM Pack库存O", "风险后追索", "同一批材料的取得本金只出现一次"):
            self.assertIn(token, text)

    def test_27_no_optimization_or_ml_code_imports_or_calls(self):
        self.assertNotIn("gurobipy", sys.modules)
        self.assertNotIn("sklearn", sys.modules)
        for path in OUT.glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    self.assertFalse(any(a.name.startswith(("gurobipy", "sklearn")) for a in node.names))
                if isinstance(node, ast.ImportFrom):
                    self.assertFalse((node.module or "").startswith(("gurobipy", "sklearn")))
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    self.assertNotIn(node.func.attr, ("optimize", "fit"))
        for key in ("gurobi_calls", "gurobi_environment_initializations", "optimize_calls", "ML_fits", "formal_experiments"):
            self.assertEqual(self.decision[key], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

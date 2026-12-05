"""Source-register consistency and given event-gate arithmetic, no optimization."""
import csv
import json
import sys
import unittest
from pathlib import Path

OUT = Path(__file__).resolve().parent


def rows(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def membership(time, intervals):
    if intervals is None:
        return "UNKNOWN"
    return "ALLOWED" if any(start <= time <= end for start, end in intervals) else "NOT_ALLOWED"


def stock_status(complete, departure, arrival, usable, reveal=0):
    """Given audit timestamps only; None is not an assumed instantaneous release."""
    if departure is not None and departure < complete:
        raise ValueError("departure before completion")
    if arrival is not None and (departure is None or arrival < departure):
        raise ValueError("arrival before departure")
    if usable is not None and (arrival is None or usable < arrival):
        raise ValueError("usable before physical arrival")
    if complete > reveal:
        return "IN_PRODUCTION"
    if departure is None or departure > reveal:
        return "T1_COMPLETE"
    if arrival is None or arrival > reveal:
        return "IN_TRANSIT"
    if usable is None:
        return "USABILITY_UNKNOWN"
    if usable > reveal:
        return "ARRIVED_UNRELEASED"
    return "OEM_USABLE"


class CalendarAuditTests(unittest.TestCase):
    def test_01_old_sources_18(self):
        self.assertEqual(len(rows("prior_sources_calendar_review.csv")), 18)

    def test_02_old_evidence_23(self):
        self.assertEqual(len(rows("prior_evidence_calendar_review.csv")), 23)

    def test_03_original_parameters_42_unchanged_assignment(self):
        data = rows("parameter_register_calendar_review.csv")
        self.assertEqual(len(data), 42)
        self.assertTrue(all(r["formal_parameter_replaced"] == "False" for r in data))

    def test_04_new_evidence_counts_and_case_grade(self):
        evidence = [r for name in ("production_opportunity_evidence.csv", "transportation_opportunity_evidence.csv",
                                   "oem_receiving_evidence.csv") for r in rows(name)]
        self.assertEqual(len(evidence), 19)
        self.assertEqual(sum(r["evidence_grade"] == "B" for r in evidence), 5)
        self.assertEqual(sum(r["evidence_grade"] == "A" for r in evidence), 0)
        self.assertTrue(all(r["current_case_support"] == "False" for r in evidence))

    def test_05_evidence_links_and_sources_resolve(self):
        sources = json.loads((OUT / "source_registry.json").read_text(encoding="utf-8"))
        self.assertEqual(len(sources), 13)
        for row in rows("evidence_transferability.csv"):
            self.assertIn(row["source_id"], sources)
            self.assertTrue(row["original_url"].startswith("https://"))
            self.assertEqual(row["current_case_value"], "NULL")

    def test_06_no_invented_numeric_calendar_instances(self):
        data = rows("calendar_scenario_design.csv")
        self.assertEqual(len(data), 9)
        for row in data:
            self.assertTrue(all(row[k] == "NULL" for k in ("baseline_value", "lower_bound", "upper_bound", "current_case_value")))
            self.assertEqual(row["execution_authorized"], "False")

    def test_07_unknown_calendar_does_not_mean_empty_calendar(self):
        self.assertEqual(membership(0, None), "UNKNOWN")
        self.assertEqual(membership(0, []), "NOT_ALLOWED")

    def test_08_given_window_membership(self):
        self.assertEqual(membership(-1, [(-2, 0)]), "ALLOWED")
        self.assertEqual(membership(1, [(-2, 0)]), "NOT_ALLOWED")

    def test_09_given_jit_sequence_remains_valid(self):
        # Hypothetical source-period event times, not an empirical appointment.
        self.assertEqual(stock_status(-1, -1, 0, 0), "OEM_USABLE")

    def test_10_completed_pack_not_yet_dispatched_stays_t1(self):
        self.assertEqual(stock_status(-1, None, None, None), "T1_COMPLETE")

    def test_11_incomplete_pack_is_not_t1_stock(self):
        self.assertEqual(stock_status(1, None, None, None), "IN_PRODUCTION")

    def test_12_dispatched_pack_not_arrived_is_not_oem(self):
        self.assertEqual(stock_status(-1, 0, 1, 1), "IN_TRANSIT")

    def test_13_arrived_but_later_release_is_not_usable_buffer(self):
        self.assertEqual(stock_status(-2, -2, -1, 1), "ARRIVED_UNRELEASED")

    def test_14_unknown_release_not_zero_delay(self):
        self.assertEqual(stock_status(-2, -2, -1, None), "USABILITY_UNKNOWN")

    def test_15_cannot_dispatch_before_completion(self):
        with self.assertRaises(ValueError):
            stock_status(0, -1, 0, 0)

    def test_16_cannot_use_before_arrival(self):
        with self.assertRaises(ValueError):
            stock_status(-2, -1, 0, -1)

    def test_17_physical_lead_not_changed_by_calendar_audit(self):
        baseline = json.loads((OUT / "baseline_identity.json").read_text(encoding="utf-8"))
        self.assertEqual(baseline["lead_periods"], [20, 1, 1])
        self.assertEqual(baseline["structural_breakpoints"], [20, 21, 22])

    def test_18_batch_and_release_notice_not_adopted_as_wait(self):
        t = next(r for r in rows("transportation_opportunity_evidence.csv") if r["evidence_id"] == "T05")
        r = next(r for r in rows("oem_receiving_evidence.csv") if r["evidence_id"] == "R04")
        self.assertEqual(t["current_case_value"], "NULL")
        self.assertIn("NOT_HOLDING_DURATION", r["constraint_semantics"])

    def test_19_booking_menu_selection_not_fixed_schedule(self):
        r = next(r for r in rows("oem_receiving_evidence.csv") if r["evidence_id"] == "R02")
        self.assertIn("ENDOGENOUS_SELECTION", r["constraint_semantics"])

    def test_20_no_gurobi_import(self):
        self.assertFalse(any(m == "gurobipy" or m.startswith("gurobipy.") for m in sys.modules))


if __name__ == "__main__":
    unittest.main(verbosity=2)

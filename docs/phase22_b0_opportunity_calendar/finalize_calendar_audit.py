"""Verify and package the independent calendar audit; no solver or ML imports."""
import csv
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        data = list(csv.DictReader(stream))
    assert data and all(None not in r and None not in r.values() for r in data), path
    return data


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    baseline = json.loads((OUT / "baseline_identity.json").read_text(encoding="utf-8"))
    sources = json.loads((OUT / "source_registry.json").read_text(encoding="utf-8"))
    production = rows(OUT / "production_opportunity_evidence.csv")
    transport = rows(OUT / "transportation_opportunity_evidence.csv")
    receiving = rows(OUT / "oem_receiving_evidence.csv")
    evidence = production + transport + receiving
    transfer = rows(OUT / "evidence_transferability.csv")
    calendars = rows(OUT / "calendar_scenario_design.csv")
    prior_sources = rows(OUT / "prior_sources_calendar_review.csv")
    prior_evidence = rows(OUT / "prior_evidence_calendar_review.csv")
    parameter_review = rows(OUT / "parameter_register_calendar_review.csv")
    original_parameters = rows(ROOT / "docs/phase22_b0_data_feasibility/b0_parameter_source_register.csv")
    test_text = (OUT / "solver_free_test_results.txt").read_text(encoding="utf-8")
    tests = re.search(r"Ran (\d+) tests in ([0-9.]+)s", test_text)
    assert tests and int(tests.group(1)) == 20 and test_text.rstrip().endswith("OK")
    assert len(re.findall(r"\.\.\. ok", test_text)) == 20
    statuses = dict(
        PRODUCTION_CALENDAR_EVIDENCE="B_OPERATING_REGIME_AND_C_PROXY; NO_CURRENT_CASE_BATCH_OR_START_CALENDAR",
        TRANSPORT_CALENDAR_EVIDENCE="B_JIS_COMPONENT_OPERATIONS_AND_C_PICKUP_RULES; NO_CURRENT_CASE_LANE_CALENDAR",
        OEM_RECEIVING_CALENDAR_EVIDENCE="C_OTHER_SITE_WINDOWS_BOOKING; CURRENT_CASE_USABLE_RELEASE_UNKNOWN",
        EXOGENOUS_TIMING_CONSTRAINTS="INDUSTRY_MECHANISMS_CONFIRMED; CASE_TRANSFER_AND_CONTROL_UNVERIFIED",
        FREE_TIMING_JIT_VALIDITY="VALID_UNDER_P0_ASSUMPTIONS; OPERATIONAL_FREEDOM_NOT_CERTIFIED",
        CALENDAR_CONSTRAINED_B0_FEASIBILITY="BLOCK_CURRENT_CASE_CALENDAR_NOT_RECOVERED",
        SCENARIO_CALENDAR_FEASIBILITY="CONDITIONAL_DESIGN_ONLY; NUMERIC_CALENDAR_NOT_FROZEN",
        INVENTORY_EXPOSURE_IDENTIFIABILITY="CONDITIONAL_GIVEN_EVENT_TRAJECTORY; EMPIRICAL_EXPOSURE_AND_FEES_UNIDENTIFIED",
        BUFFER_POSITION_IDENTIFIABILITY="CONDITIONAL; NO_NEW_ECONOMIC_ADVANTAGE_CERTIFIED",
        CCG_REUSABILITY="CONDITIONAL_STRUCTURE_ONLY; INTERFACE_AND_DOMAIN_REVALIDATION_REQUIRED",
        RECOMMENDED_ROUTE="A_FREE_TIMING_REFERENCE_PLUS_C_CONDITIONAL_PROTOCOL; B_BLOCKED_UNTIL_CASE_CALENDAR",
        MODEL_IMPLEMENTATION_READINESS="BLOCK",
        SOLVER_EXECUTION_AUTHORIZED=False)
    grades = dict(Counter(r["evidence_grade"] for r in evidence))
    decision = dict(task="Phase 2.2 B0 Exogenous Opportunity Calendar Feasibility Audit", date="2026-11-30",
                    baseline=baseline, statuses=statuses,
                    grading_definition=dict(A="Current case enterprise direct evidence", B="Reliable automotive battery operations",
                                            C="Other automotive or academic proxy", D="Unverified hypothesis"),
                    counts=dict(prior_sources_reviewed=18, prior_evidence_reviewed=23, original_parameters_reviewed=42,
                                relevant_sources=13, new_original_sources=9, old_source_reopened_in_body=1,
                                prior_verified_sources_retained_with_limits=3,
                                new_evidence=19, production=7, transport=6, receiving=6,
                                grade_A=grades.get("A", 0), grade_B=grades.get("B", 0), grade_C=grades.get("C", 0),
                                grade_D_operating_evidence=grades.get("D", 0), actual_case_calendar_rows=0,
                                scenario_design_rows=9, numeric_calendar_instances=0),
                    actual_case_unknowns=dict(enterprise_mapping=None, production_batch_and_start_dates=None,
                                             dedicated_resource_reservation=None, pickup_or_dispatch_dates=None,
                                             receiving_windows_and_bookings=None, available_stock_release_times=None,
                                             minimum_pack_batch=None, date_dependent_transport_lead=None,
                                             extra_protection_order_permission=None, calendar_to_source_period_mapping=None),
                    key_findings=["Operational timing mechanisms exist; current case transfer is not established",
                                  "Release/frozen-demand horizons are not physical start opportunities",
                                  "Normal-order schedules do not automatically authorize protective extra orders",
                                  "An exogenous slot menu may contain an endogenous first-stage booking choice",
                                  "Finished, dispatched, arrived and released-usable quantities are different",
                                  "Ten-working-day defect notification is not a mandatory inspection wait",
                                  "No universal minimum Pack batch or date-varying travel lead was recovered",
                                  "Source20/1/1 and structural20/21/22 remain unchanged"],
                    safeguards=dict(legal_jit_options_preserved=True, minimum_dwell_added=False,
                                    artificial_departure_date_added=False, numerical_calendar_assigned=False,
                                    independent_positive_inspection_lag_added=False, new_risk_categories_added=False,
                                    calendar_scenarios_pooled_into_frozen_uncertainty=False),
                    access_limits="See source_access_log.csv; third-party-only excerpts not used; some prior sources not reopened in full",
                    external_file_sha256="NOT_CAPTURED; original web-body/previous verified evidence locators retained",
                    tests=dict(result="PASS", tests=int(tests.group(1)), failures=0, errors=0,
                               wall_test_seconds=float(tests.group(2)), raw_transcript="solver_free_test_results.txt",
                               test_source_sha256=sha(OUT / "test_calendar_semantics.py"),
                               scope="Metadata and given event-gate semantics; no optimized policy or Oracle label"),
                    execution=dict(gurobi_imports=0, gurobi_calls=0, optimize_calls=0, ml_fits=0, formal_experiments=0,
                                   formal_model_modifications=0, formal_data_modifications=0, bom_modifications=0,
                                   uncertainty_modifications=0, L1_L2_L3_modifications=0, formal_ccg_modifications=0,
                                   original_experiment_config_modifications=0, original_audit_modifications=0,
                                   pr_merges=0, solver_execution_authorized=False),
                    next_state="STOPPED_FOR_HUMAN_REVIEW")
    dump("opportunity_calendar_decision.json", decision)
    protected = rows(OUT / "protected_input_sha256.csv")
    changed = [r["path"] for r in protected if not Path(r["path"]).is_file() or sha(Path(r["path"])) != r["sha256"]]
    before = (OUT / "workspace_status_before.txt").read_text(encoding="utf-8-sig").splitlines()
    after = subprocess.check_output(["git", "status", "--short", "--untracked-files=normal"], cwd=ROOT, text=True, encoding="utf-8").splitlines()
    (OUT / "workspace_status_after.txt").write_text("\n".join(after) + "\n", encoding="utf-8")
    required = ["opportunity_calendar_audit.md", "production_opportunity_evidence.csv", "transportation_opportunity_evidence.csv",
                "oem_receiving_evidence.csv", "evidence_transferability.csv", "event_flow_design.md",
                "calendar_scenario_design.csv", "b0_calendar_route_comparison.csv", "opportunity_calendar_decision.json"]
    checks = dict(
        required_nine_files_present=all((OUT / p).is_file() for p in required),
        old_18_sources_23_evidence_42_parameters_restored=[len(prior_sources), len(prior_evidence), len(parameter_review)] == [18, 23, 42],
        old_parameter_names_values_and_classifications_preserved=[(r["parameter_name"], r["original_value"], r["prior_classification"]) for r in parameter_review]
            == [(r["parameter_name"], r["current_value"], r["classification"]) for r in original_parameters],
        evidence_counts_7_6_6=[len(production), len(transport), len(receiving)] == [7, 6, 6],
        nineteen_unique_evidence_ids=len({r["evidence_id"] for r in evidence}) == 19,
        sources_resolve=all(r["source_id"] in sources and r["original_url"] == sources[r["source_id"]]["original_url"] for r in evidence),
        original_links_locators_issuers_present=all(r["original_url"].startswith("https://") and r["locator"] and r["issuer"] and r["unit"] for r in evidence),
        no_current_case_A_calendar_claim=grades.get("A", 0) == 0 and all(r["current_case_support"] == "False" for r in evidence),
        grades_5_B_14_C=grades == {"B": 5, "C": 14},
        transfer_rows_match_evidence_ids={r["evidence_id"] for r in transfer} == {r["evidence_id"] for r in evidence},
        no_formal_calendar_parameters_assigned=all(r["formal_parameter_assigned"] == "False" and r["current_case_value"] == "NULL" for r in evidence),
        nine_calendar_designs_without_numbers=len(calendars) == 9 and all(all(r[k] == "NULL" for k in ("baseline_value", "lower_bound", "upper_bound", "current_case_value")) for r in calendars),
        ten_dimensional_route_comparison=len(rows(OUT / "b0_calendar_route_comparison.csv")) == 10,
        raw_test_transcript_20_passed=int(tests.group(1)) == 20 and test_text.rstrip().endswith("OK"),
        frozen_counts_and_breakpoints=baseline["frozen_entries"] == 915 and baseline["source_sheet_count"] == 12 and baseline["structural_breakpoints"] == [20, 21, 22],
        protected_1606_inputs_unchanged=len(protected) == 1606 and not changed,
        outside_audit_directory_git_state_unchanged=[s for s in before if "docs/phase22_b0_opportunity_calendar/" not in s]
            == [s for s in after if "docs/phase22_b0_opportunity_calendar/" not in s],
        empirical_calendar_unknowns_still_null=all(v is None for v in decision["actual_case_unknowns"].values()),
        no_gurobi_imports=not any(m == "gurobipy" or m.startswith("gurobipy.") for m in sys.modules),
        implementation_block_and_authorization_false=statuses["MODEL_IMPLEMENTATION_READINESS"] == "BLOCK" and statuses["SOLVER_EXECUTION_AUTHORIZED"] is False)
    result = dict(status="PASS" if all(checks.values()) else "FAIL", static_checks=len(checks), checks=checks,
                  solver_free_tests=20, protected_files=len(protected), changed_protected_files=changed,
                  limitation="Local integrity/schema checks do not establish empirical transferability or optimal position superiority")
    dump("final_integrity_audit.json", result)
    with (OUT / "sha256_manifest.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows(dict(path=p.name, sha256=sha(p)) for p in sorted(OUT.iterdir()) if p.is_file() and p.name != "sha256_manifest.csv")
    print(json.dumps(result, ensure_ascii=True))
    assert all(checks.values()), "Audit packaging checks failed; retain BLOCK"


if __name__ == "__main__":
    main()

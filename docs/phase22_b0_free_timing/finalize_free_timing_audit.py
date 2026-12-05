"""Package the design and verify protected inputs; never run an optimizer."""
import csv
import hashlib
import json
import re
import subprocess
import sys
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


def dump(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    baseline = json.loads((OUT / "baseline_identity.json").read_text(encoding="utf-8"))
    tests = (OUT / "solver_free_test_results.txt").read_text(encoding="utf-8")
    test_result = re.search(r"Ran (\d+) tests in ([0-9.]+)s", tests)
    assert test_result and int(test_result.group(1)) == 24 and tests.rstrip().endswith("OK")
    assert len(re.findall(r"\.\.\. ok", tests)) == 24
    events = rows(OUT / "pre_disruption_event_flow.csv")
    states = rows(OUT / "inventory_state_transition.csv")
    forms = rows(OUT / "buffer_form_identifiability.csv")
    positions = rows(OUT / "buffer_position_identifiability.csv")
    statuses = dict(
        FREE_TIMING_MATHEMATICAL_VALIDITY="CONDITIONAL_SPECIFICATION_COMPLETE; NOT_OPERATIONAL_CALIBRATION",
        PRE_DISRUPTION_STATE_VALIDITY="CONDITIONAL_FULL_BALANCE_FIXED_LEADS_AND_QUALIFIED_ARRIVAL",
        LEGAL_JIT_HANDLING="PASS_PRESERVED_IN_Q; QR_ONLY_EXPLICIT_THROUGHPUT_CONSTRAINTS",
        BUFFER_FORM_IDENTIFIABILITY="PASS_SOURCE_PHYSICAL_CLASSES; CONDITIONAL_EFFECT_SEPARATION",
        BUFFER_POSITION_IDENTIFIABILITY="CONDITIONAL; NEW_OPTIMAL_POSITION_SETS_NOT_COMPUTED",
        ECONOMIC_BUDGET_FEASIBILITY="BLOCK_INSTANCE_VALUES_AND_LEDGER_MAPPING",
        MULTIPLE_OPTIMA_RESOLUTION="PASS_PROTOCOL_ONLY; NEW_OPTIMAL_SETS_NOT_COMPUTED; ORIGINAL_REPRESENTATIVE_ISSUE_OPEN",
        CCG_REUSABILITY="CONDITIONAL_FULL_BLOCK_STRUCTURE; NEW_INTERFACE_AND_DOMAIN_CERTIFICATION_REQUIRED",
        MINIMUM_EXPERIMENT_READINESS="DESIGN_COMPLETE; NUMERIC_PROTOCOL_BLOCKED; NO_FORMAL_RUNS",
        MODEL_IMPLEMENTATION_READINESS="BLOCK",
        SOLVER_EXECUTION_AUTHORIZED=False)
    decision = dict(task="Phase 2.2 Free-Timing B0 Minimum Formulation Audit", date="2026-11-30", baseline=baseline,
                    statuses=statuses,
                    baseline_names=dict(P0="Q-only endpoint projection with base acquisition/processing/transport ledger",
                                        P1="All source-period free-timing state-flow model with same base ledger; not the former calendarP1",
                                        P2="P1 plus declared nonduplicated site/pipeline exposure costs"),
                    resource_variants=dict(Q="Window-total dedicated quotas; concentration allowed under stated conditions",
                                           QR="Optional additional stationary per-period throughput; all dates remain allowed",
                                           QR_actual_values_assigned=False, QR_execution_approved=False),
                    comparison_propositions=dict(P0Q_vs_P1Q="Equal projected endpoints/service under declared Q and qualification assumptions",
                                                 P1QR_vs_P0Q="Subset and no larger service; extra rate resource changes the comparison",
                                                 P2_vs_same_physical_P1="Nonnegative added costs shrink plan affordability at same nominal B",
                                                 P2_site_Q="Equal minimum endpoint cost and value; zero-site-holding JIT exists",
                                                 P2_full_Q="Equivalent to P0 with matched effective pipeline-inclusive coefficients",
                                                 QR_holding="Positive exposure may be forced by throughput without a calendar or minimum dwell"),
                    formula_F13="H_T_min(m;c)=sum(floor(j/c),j=0..m-1), c positive integer, other resources sufficient",
                    qualified_arrival=dict(mathematical_convention="Only qualified complete/arrived output entersT/O",
                                           empirical_release_time=None, unknown_actual_acceptance_not_assumed=True,
                                           no_positive_inspection_delay_added=True),
                    unknown_parameters=dict(operational_W=None, C_pre_sum=None, F_pre_sum=None, S_pre_sum=None, U_pre_sum=None,
                                            cbar=None, fbar=None, a=None, k_P=None, k_F=None, B_pre=None,
                                            node_holding_rates=None, pipeline_holding_rates=None, budget_unit_mapping=None,
                                            preparation_storage_limits=None),
                    unknown_results=dict(new_optimal_service=None, new_minimum_cost=None, new_position_ranges=None,
                                         new_optimal_policy_count=None, new_configuration_switches=None),
                    safeguards=dict(no_calendar_added=True, no_minimum_holding_time=True, no_deleted_legal_source_period=True,
                                    no_epsilon_objective=True, no_rate_values_adopted=True, no_risk_or_BOM_change=True,
                                    no_claim_that_formulas_imply_GO=True),
                    tests=dict(status="PASS", count=24, failures=0, errors=0, seconds=float(test_result.group(2)),
                               raw_output="solver_free_test_results.txt", source_sha256=sha(OUT / "test_free_timing_math.py"),
                               existing_ledger_helper_sha256=sha(ROOT / "docs/phase22_b0_jit_identifiability/test_temporal_math.py"),
                               scope="Given-flow conservation, rate lower-bound witnesses, matched-cost identities and metadata; no new Q/V optimum"),
                    execution=dict(gurobi_imports=0, gurobi_calls=0, optimize_calls=0, ml_fits=0, formal_experiments=0,
                                   formal_model_modifications=0, formal_data_modifications=0, bom_modifications=0,
                                   uncertainty_modifications=0, L1_L2_L3_modifications=0, formal_ccg_modifications=0,
                                   original_audit_modifications=0, pr_merges=0, solver_execution_authorized=False),
                    next_state="STOPPED_FOR_HUMAN_REVIEW")
    dump("free_timing_decision.json", decision)
    protected = rows(OUT / "protected_input_sha256.csv")
    changed = [r["path"] for r in protected if not Path(r["path"]).is_file() or sha(Path(r["path"])) != r["sha256"]]
    before = (OUT / "workspace_status_before.txt").read_text(encoding="utf-8-sig").splitlines()
    after = subprocess.check_output(["git", "status", "--short", "--untracked-files=normal"], cwd=ROOT, text=True, encoding="utf-8").splitlines()
    (OUT / "workspace_status_after.txt").write_text("\n".join(after) + "\n", encoding="utf-8")
    required = ["free_timing_model_formulation.md", "pre_disruption_event_flow.csv", "inventory_state_transition.csv",
                "buffer_form_identifiability.csv", "buffer_position_identifiability.csv", "budget_cost_feasibility.md",
                "ccg_free_timing_extension.md", "minimum_validation_experiment.md", "free_timing_decision.json"]
    checks = dict(
        nine_required_deliverables_present=all((OUT / name).is_file() for name in required),
        prior_six_packages_restored=baseline["prior_six_folders_read"] == 6 and baseline["prior_text_tables_json_read"] == 89,
        frozen_915_entries_and_5_code_hashes_verified=baseline["frozen_entries"] == 915 and baseline["code_hashes"] == 5,
        all_twelve_source_sheets_read=baseline["sheets"] == 12,
        original_BOM_and_leads_retained=[r[1] for r in baseline["battery_recipe"]] == [10, 6, 4] and baseline["lead_periods"] == [20, 1, 1],
        all_source_risk_profiles_retained=baseline["frozen_profiles"] == 55 and not baseline["cross_version_inputs_used"],
        tables_have_9_events_8_states_3_forms_3_positions=[len(events), len(states), len(forms), len(positions)] == [9, 8, 3, 3],
        first_stage_events_common=all(r["information_time"] == "PRE_REVEAL_COMMON" for r in events[:7]),
        L1_release_is_post_reveal=events[-1]["information_time"] == "POST_REVEAL_SCENARIO_DEPENDENT",
        qualified_OEM_input_not_silently_certified=next(r for r in events if r["event_id"] == "E07")["formal_implementation"] == "NEW_INPUT_QUALIFICATION_NOT_CERTIFIED",
        new_position_extrema_and_counts_null=all(all(r[k] == "NULL" for k in ("R0_min", "R0_max", "R1_min", "R1_max"))
                                               and r["number_equal_service_equal_cost_policies"] == "NULL_NOT_COMPUTED" for r in positions),
        no_new_service_values_in_form_table=all(r["new_Q_value"] == "NULL_NOT_COMPUTED" for r in forms),
        no_cost_or_capacity_values_assigned=all(v is None for v in decision["unknown_parameters"].values()),
        no_new_optimality_results_claimed=all(v is None for v in decision["unknown_results"].values()),
        optional_stationary_rate_not_authorized=decision["resource_variants"]["QR_execution_approved"] is False,
        raw_test_log_24_passed=int(test_result.group(1)) == 24 and tests.rstrip().endswith("OK"),
        protected_1631_inputs_unchanged=len(protected) == 1631 and not changed,
        outside_directory_git_state_unchanged=[s for s in before if "docs/phase22_b0_free_timing/" not in s]
                                             == [s for s in after if "docs/phase22_b0_free_timing/" not in s],
        no_solver_import=not any(m == "gurobipy" or m.startswith("gurobipy.") for m in sys.modules),
        implementation_block_authorization_false=statuses["MODEL_IMPLEMENTATION_READINESS"] == "BLOCK" and statuses["SOLVER_EXECUTION_AUTHORIZED"] is False)
    result = dict(status="PASS" if all(checks.values()) else "FAIL", static_checks=len(checks), checks=checks,
                  solver_free_tests=24, protected_files=len(protected), changed_protected_files=changed,
                  limitation="Static checks and supplied-flow witnesses do not certify source-instance optimal values, complete policy sets or implementation readiness")
    dump("final_integrity_audit.json", result)
    with (OUT / "sha256_manifest.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows(dict(path=p.name, sha256=sha(p)) for p in sorted(OUT.iterdir()) if p.is_file() and p.name != "sha256_manifest.csv")
    print(json.dumps(result, ensure_ascii=True))
    assert all(checks.values()), "Package checks failed; retain BLOCK"


if __name__ == "__main__":
    main()

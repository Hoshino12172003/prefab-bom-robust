"""Package this mathematical audit; no solver/model execution or test rerun."""
import csv
import hashlib
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def dump(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    baseline = json.loads((OUT / "baseline_identity.json").read_text(encoding="utf-8"))
    spec = importlib.util.spec_from_file_location("jit_audit_math", OUT / "test_temporal_math.py")
    math = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(math)
    # The 24 tests already ran successfully in the recorded tool execution.
    # Only names and given witness ledgers are read here; no test rerun.
    names = unittest.defaultTestLoader.getTestCaseNames(math.TemporalMathTests)
    assert len(names) == 24
    witnesses = math.witness_records()
    dump("temporal_witnesses.json", dict(scope="Given mathematical constructions, not formal experiments or Oracle outputs",
                                         witnesses=witnesses, optimized_policies=0, Oracle_evaluations=0))
    test_record = dict(command="python -B docs/phase22_b0_jit_identifiability/test_temporal_math.py",
                       result="PASS", observed_tests=24, observed_failures=0, observed_errors=0,
                       observed_wall_test_seconds=0.011, tests=names,
                       test_source_sha256=sha(OUT / "test_temporal_math.py"),
                       record_type="Observed successful terminal execution; not an independent replay or raw transcript")
    dump("solver_free_test_results.json", test_record)
    (OUT / "static_test_results.txt").write_text(
        "Observed command: " + test_record["command"] + "\n"
        "Observed result: Ran 24 tests in 0.011s; OK\n"
        "Failures=0; errors=0; Gurobi imports=0; optimize calls=0\n"
        "Scope: given flow ledgers, event compression, units and old archived cost identity.\n"
        "No source-instance service optimum or full optimal set was computed.\n"
        "This file summarizes the observed terminal execution; it is not a raw transcript.\n"
        + "\n".join("PASS " + name for name in names) + "\n", encoding="utf-8")
    trace = [
        ("C/T/O physical states", "J01-J03,J10", "src/prefab_v25/data.py:5-21", "XLSB BOM/arcs;10/6/4;20/1/1", "Source semantics exist; new preparation equations not implemented"),
        ("Production and transport completion", "J01-J04", "src/prefab_v25/model.py:35-50", "Original post-period t+lead convention", "Existing post recourse only; event prep is design"),
        ("First-stage boundary", "J10", "artifacts/v25_phase22_20261110_222857/direct_diagnostics.py:55-76", "Terminal buffers andL1 cumulative release", "Current terminal interface exists; prep plans not implemented"),
        ("Preparation exposure", "J05,J08,J09", "docs/phase22_b0_jit_identifiability/test_temporal_math.py:ledger", "Fixed source leads; derived given-flow integration", "Independent audit helper only; no formal feature/model code"),
        ("Preparation cost and budget", "J06", "artifacts/v25_phase22_20261110_222857/direct_diagnostics.py:54", "Old B=rK and endpoint value proxies; new feesNULL", "Old budget exists; J06 not implemented or calibrated"),
        ("Objective layers", "R0/R1/R2", "artifacts/v25_phase22_20261110_222857/direct_diagnostics.py:79", "Formal maxZ; frozen documentation cost/lex reporting", "Cost/lex not solver objectives in formal code"),
        ("Representative mismatch", "multiple_optima_implications.md:section3", "artifacts/v25_phase22_20261110_222857/design.py:162-182", "Archived pair304,1,0 and304,0,1", "Existing issue retained; not fixed")]
    with (OUT / "variable_equation_code_trace.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ["item", "formula", "code", "data_or_evidence", "implementation_boundary"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(dict(zip(fields, row)) for row in trace)
    statuses = dict(
        JIT_DEGENERACY_CONFIRMED="YES_UNDER_P0_CONDITIONS; NOT_A_FORMAL_CODE_LEADTIME_BUG",
        ROOT_CAUSE="FREE_TIMING_WITH_WINDOW_TOTAL_QUOTAS_AND_NONNEGATIVE_NODE_HOLDING; NO_EXOGENOUS_OPPORTUNITY_CALENDAR",
        TEMPORAL_STATE_TRACKING_REQUIRED="YES_FOR_EXPOSURE; ENDPOINT_PROJECTION_ONLY_WITH_PROVED_P0_CONDITIONS",
        INVENTORY_EXPOSURE_IDENTIFIABLE="CONDITIONAL_GIVEN_FLOWS_AND_DATES; EMPIRICAL_HOLDING_COST_UNIDENTIFIED",
        BUFFER_FORM_IDENTIFIABLE="PASS_PHYSICAL_CLASSES; CONDITIONAL_EFFECT_SEPARATION",
        BUFFER_POSITION_IDENTIFIABLE="CONDITIONAL; NO_NEW_ECONOMIC_ADVANTAGE_CERTIFIED",
        MULTIPLE_OPTIMA_RESOLUTION="PASS_PROTOCOL_ONLY; NEW_OPTIMAL_SETS_NOT_COMPUTED; ORIGINAL_REPRESENTATIVE_ISSUE_OPEN",
        CCG_REUSABILITY="CONDITIONAL_STRUCTURE_ONLY; INTERFACE_AND_DOMAIN_REVALIDATION_REQUIRED",
        RECOMMENDED_FORMULATION="DATA_GATED_EVENT_BALANCE_PLUS_EXPOSURE; A_AS_JIT_LIMIT_CASE",
        MODEL_IMPLEMENTATION_READINESS="BLOCK_PENDING_OPPORTUNITY_DATA_LEDGER_EVENT_EQUIVALENCE_AND_OPTIMAL_SET_REVIEW",
        SOLVER_EXECUTION_AUTHORIZED=False)
    decision = dict(task="Phase 2.2 B0 JIT Degeneracy and Buffer Position Identifiability Audit",
                    date="2026-11-30", baseline=baseline, statuses=statuses,
                    source_code_leadtime_omission_found=False,
                    formal_B0_implementation_exists=False,
                    p0_site_holding_sensitivity_of_minimum_endpoint_formation_cost="ZERO_UNDER_STATED_CONDITIONS",
                    p0_all_optimal_schedules_jit="NOT_CLAIMED",
                    p0_plateau="W>=22 only with fixed total resources and P0 assumptions",
                    key_counterexamples=["same terminalT withH_T0or2", "same terminalO withH_O0or2",
                                         "artificial event grid can create positive wait by deleting valid dates",
                                         "external opportunities can induce positive exposure without minimum dwell",
                                         "fixed-lead pipeline fee columns are collinear"],
                    safeguards=dict(minimum_holding_time_added=False, artificial_early_arrival_required=False,
                                    epsilon_objective_used=False, new_risk_type_added=False,
                                    old_optional_minimum_dwell_suggestion_adopted=False),
                    unknowns=dict(real_preparation_window=None, actual_pre_opportunity_calendar=None,
                                  dedicated_quota_values=None, preparation_site_storage=None,
                                  unit_acquisition_and_incremental_fees=None, node_holding_fees=None,
                                  account_ownership_and_budget_mapping=None,
                                  new_B0_unique_policy=None, new_B0_complete_position_bounds=None),
                    historical_optimal_set_evidence="77 archived label-condition pairs; not complete sets or independent networks",
                    tests=test_record,
                    execution=dict(gurobi_imports=0, gurobi_calls=0, optimize_calls=0, ml_fits=0,
                                   formal_experiments=0, formal_model_modifications=0, formal_code_modifications=0,
                                   formal_data_modifications=0, bom_modifications=0, uncertainty_modifications=0,
                                   formal_ccg_modifications=0, previous_audit_modifications=0, pr_merges=0,
                                   solver_execution_authorized=False),
                    next_state="STOPPED_FOR_HUMAN_REVIEW")
    dump("jit_identifiability_decision.json", decision)
    required = ["jit_degeneracy_root_cause.md", "temporal_modeling_options.md", "inventory_exposure_formulation.md",
                "buffer_position_identifiability.md", "multiple_optima_implications.md", "ccg_temporal_extension_review.md",
                "jit_identifiability_decision.json"]
    protected = read_csv(OUT / "protected_input_sha256.csv")
    changes = [r["path"] for r in protected if not Path(r["path"]).is_file() or sha(Path(r["path"])) != r["sha256"]]
    before = (OUT / "workspace_status_before.txt").read_text(encoding="utf-8-sig").splitlines()
    after = subprocess.check_output(["git", "status", "--short", "--untracked-files=normal"], cwd=ROOT, text=True, encoding="utf-8").splitlines()
    (OUT / "workspace_status_after.txt").write_text("\n".join(after) + "\n", encoding="utf-8")
    checks = dict(
        required_seven_files_present=all((OUT / name).is_file() for name in required),
        baseline_915_entries_verified=baseline["frozen_entries"] == 915,
        all_twelve_source_sheets_read=baseline["sheets"] == 12,
        correct_source_bom_and_leads=baseline["lead_periods"] == [20, 1, 1] and [r[1] for r in baseline["battery_recipe"]] == [10, 6, 4],
        protected_1586_files_unchanged=len(protected) == 1586 and not changes,
        outside_directory_git_state_unchanged=[s for s in before if "docs/phase22_b0_jit_identifiability/" not in s]
                                             == [s for s in after if "docs/phase22_b0_jit_identifiability/" not in s],
        no_solver_imports=not any(m == "gurobipy" or m.startswith("gurobipy.") for m in sys.modules),
        seven_given_witnesses_not_Oracle_labels=len(witnesses) == 7 and all(w["Oracle_Q"] == "NOT_COMPUTED" for w in witnesses),
        all_given_witness_time_partitions_hold=all(sum(w["exposure"].values()) == w["genealogy_time"] for w in witnesses),
        all_given_witness_pipeline_exposures_hold=all([w["exposure"][s] for s in ("U", "WIP", "V")]
                                                    == [20*w["quantities"][0], w["quantities"][1], w["quantities"][2]] for w in witnesses),
        empirical_unknowns_not_filled=all(v is None for v in decision["unknowns"].values()),
        authorization_false_and_implementation_blocked=statuses["SOLVER_EXECUTION_AUTHORIZED"] is False
                                                   and statuses["MODEL_IMPLEMENTATION_READINESS"].startswith("BLOCK"),
        no_minimum_dwell_or_epsilon_added=not decision["safeguards"]["minimum_holding_time_added"]
                                        and not decision["safeguards"]["epsilon_objective_used"],
        historical_scope_preserved=baseline["archived_economic_tie_records"] == 77,
        observed_test_count_matches_existing_test_file=len(names) == test_record["observed_tests"])
    validation = dict(status="PASS" if all(checks.values()) else "FAIL", static_checks=len(checks), checks=checks,
                      observed_solver_free_tests=24, protected_files=len(protected), changed_files=changes,
                      scope="Local identity and arithmetic only; not a new optimum, empirical cost fit or formal-runner certification")
    dump("final_integrity_audit.json", validation)
    with (OUT / "sha256_manifest.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows(dict(path=p.name, sha256=sha(p)) for p in sorted(OUT.iterdir()) if p.is_file() and p.name != "sha256_manifest.csv")
    print(json.dumps(validation, ensure_ascii=True))
    assert all(checks.values()), "Package validation failed; implementation remains BLOCK"


if __name__ == "__main__":
    main()

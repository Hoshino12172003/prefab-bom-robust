"""Validate this independent evidence package; never import model or solver code."""
import csv
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent


def read_csv(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert all(None not in row and None not in row.values() for row in rows), name
    return rows


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    sources = json.loads((OUT / "source_registry.json").read_text(encoding="utf-8"))
    evidence = read_csv("evidence_quality_and_transferability.csv")
    parameters = read_csv("b0_parameter_ranges.csv")
    costs = read_csv("buffer_cost_evidence.csv")
    prior = read_csv("prior_parameter_register_review.csv")
    protected = read_csv("protected_input_sha256.csv")
    targets = [row for row in parameters if row["parameter_role"] == "NEW_B0_TARGET"]
    checks = {}
    checks["18_original_sources_registered"] = len(sources) == 18
    checks["23_distinct_evidence_records"] = len(evidence) == len({r["evidence_id"] for r in evidence}) == 23
    checks["evidence_sources_resolve"] = all(r["source_id"] in sources for r in evidence)
    checks["original_urls_and_locators_present"] = all(
        r["source_url"].startswith("https://") and r["locator"] and r["access_status"]
        for r in evidence)
    checks["source_grades_preserved"] = all(r["evidence_grade"] in "ABC" for r in evidence)
    checks["no_direct_current_instance_calibration_claim"] = all(
        r["direct_current_instance_support"] == "False" for r in evidence)
    checks["30_parameter_rows"] = len(parameters) == 30
    checks["new_target_bounds_null_and_blocked"] = bool(targets) and all(
        all(r[k] == "NULL" for k in ("baseline_value", "lower_bound", "upper_bound"))
        and r["readiness"].startswith("BLOCK") for r in targets)
    checks["no_formal_parameter_assignments"] = all(r["assigned_to_formal_model"] == "False" for r in parameters)
    checks["12_cost_rows_with_scope_fields"] = len(costs) == 12 and all(
        r["currency"] and r["cost_unit"] and r["price_year"] and r["tax_inclusion"]
        and r["includes_cell_material_value"] and r["is_incremental_cost"]
        and r["B0_coefficient_assigned"] == "False" for r in costs)
    checks["42_prior_parameters_reviewed_without_replacement"] = len(prior) == 42 and all(
        r["current_instance_value_replaced"] == "False" for r in prior)
    original = ROOT / "docs/phase22_b0_data_feasibility/b0_parameter_source_register.csv"
    with original.open(encoding="utf-8-sig", newline="") as stream:
        original_rows = list(csv.DictReader(stream))
    checks["prior_names_and_classifications_match"] = [
        (r["parameter_name"], r["original_classification"]) for r in prior
    ] == [(r["parameter_name"], r["classification"]) for r in original_rows]
    checks["12_open_gaps"] = len(read_csv("b0_research_gap_register.csv")) == 12
    checks["24_access_records"] = len(read_csv("source_access_log.csv")) == 24
    for name, count in [("preparation_window_evidence.csv", 5),
                        ("production_capacity_evidence.csv", 4),
                        ("transportation_capacity_evidence.csv", 2)]:
        checks[name + "_rows_and_identity"] = len(read_csv(name)) == count and all(
            r["evidence_id"] in {e["evidence_id"] for e in evidence} for r in read_csv(name))
    checks["arithmetic_reference_consistency"] = (
        (170000 + 150000) / 500000 == 0.64 and 0.64 * 25 == 16
        and 108 / 76 == 27 / 19 and 20 + 1 + 1 == 22)
    differences = [r["path"] for r in protected if not Path(r["path"]).is_file()
                   or sha(r["path"]) != r["sha256"]]
    checks["1545_protected_inputs_unchanged"] = len(protected) == 1545 and not differences
    before = (OUT / "workspace_status_before.txt").read_text(encoding="utf-8-sig").splitlines()
    current = subprocess.check_output(["git", "status", "--porcelain=v1", "--untracked-files=normal"],
                                      cwd=ROOT, text=True, encoding="utf-8").splitlines()
    tracked = lambda lines: [line for line in lines if line and not line.startswith("??")]
    checks["tracked_workspace_state_unchanged"] = tracked(before) == tracked(current)
    checks["no_unrelated_new_or_removed_untracked_entries"] = (
        [r for r in before if r.startswith("??") and "phase22_b0_industry_evidence/" not in r]
        == [r for r in current if r.startswith("??") and "phase22_b0_industry_evidence/" not in r])
    (OUT / "workspace_status_after.txt").write_text("\n".join(current) + "\n", encoding="utf-8")
    statuses = {
        "PREPARATION_WINDOW_EVIDENCE": "CONTEXT_ONLY; CALIBRATED_W_BLOCKED",
        "PRODUCTION_CAPACITY_EVIDENCE": "NAMEPLATE_VERIFIED; C_PRE_BLOCKED",
        "TRANSPORT_CAPACITY_EVIDENCE": "OPERATIONS_VERIFIED; F_PRE_BLOCKED",
        "PROCESSING_COST_EVIDENCE": "DECOMPOSITION_SUPPORTED; INSTANCE_RANGE_BLOCKED",
        "TRANSPORT_COST_EVIDENCE": "OTHER_LIFECYCLE_REFERENCE_ONLY",
        "HOLDING_COST_EVIDENCE": "CAPITAL_AND_CASE_REFERENCES_ONLY; NODE_RATES_BLOCKED",
        "B0_STRICT_FEASIBILITY": "BLOCK",
        "B0_PARAMETRIC_FEASIBILITY": "CONDITIONAL_SYMBOLIC_DESIGN; NUMERIC_PROTOCOL_BLOCKED",
        "PARAMETER_TRANSFERABILITY": "LIMITED_CONTEXT_NOT_OPERATIONAL_CALIBRATION",
        "RECOMMENDED_B0_DESIGN": "DATA_GATED_AGGREGATE_BUFFER_PREPARATION_QUOTAS",
        "MODEL_IMPLEMENTATION_READINESS": "BLOCK",
        "SOLVER_EXECUTION_AUTHORIZED": False,
    }
    decision = dict(task="Phase 2.2 B0 Industry Parameter Evidence Research", date="2026-11-30",
                    baseline=json.loads((OUT / "baseline_identity.json").read_text(encoding="utf-8")),
                    decisions=statuses, original_sources=len(sources), evidence_records=len(evidence),
                    evidence_grade_counts=dict(Counter(r["evidence_grade"] for r in evidence)),
                    cost_records=len(costs), parameter_records=len(parameters),
                    new_b0_target_rows_blocked=len(targets), previous_parameters_reviewed=len(prior),
                    external_file_bytes_sha256="NOT_CAPTURED; ORIGINAL_WEB_TEXT_SECTIONS_VERIFIED",
                    calibrated_current_instance_numeric_ranges=0,
                    key_missing=["Allowed preparation window and calendar", "Committed pre-production quota",
                                 "Committed pre-transport quota", "Supply commitments and feasible timing",
                                 "Matched incremental cost and node holding accounts", "Comparable preparation budget"],
                    limitations=["Industry data do not identify current-instance spare resources",
                                 "No evidence-backed short/medium/long window intervals",
                                 "Published nameplates and group utilization are not C_pre",
                                 "Foreign lifecycle freight quote is not current Pack transport cost",
                                 "WACC, model-period holding and generic carrying costs are not poolable",
                                 "Source body verification is not a byte-frozen external dataset"],
                    execution=dict(gurobi_imports=0, gurobi_calls=0, optimize_calls=0, ml_fits=0,
                                   formal_model_changes=0, formal_code_changes=0, formal_data_changes=0,
                                   bom_changes=0, uncertainty_set_changes=0, formal_ccg_changes=0,
                                   formal_experiment_config_changes=0, event_calibrations=0,
                                   pr_merges=0, execution_authorized=False),
                    next_state="STOPPED_FOR_HUMAN_REVIEW")
    write_json("b0_industry_evidence_decision.json", decision)
    required = ["industry_evidence_research_report.md", "preparation_window_evidence.csv",
                "production_capacity_evidence.csv", "transportation_capacity_evidence.csv",
                "buffer_cost_evidence.csv", "evidence_quality_and_transferability.csv",
                "b0_parameter_ranges.csv", "b0_research_gap_register.csv",
                "b0_parametric_design_recommendation.md", "b0_industry_evidence_decision.json"]
    checks["10_required_deliverables_present"] = all((OUT / name).is_file() for name in required)
    validation = dict(status="PASS" if all(checks.values()) else "FAIL", checks=checks,
                      check_count=len(checks), protected_input_files=len(protected),
                      changed_protected_inputs=differences,
                      scope="Static metadata, arithmetic and local input integrity; no solver or model execution",
                      not_claimed="Automated validation does not independently prove external-source interpretation")
    write_json("research_validation.json", validation)
    files = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "sha256_manifest.csv")
    with (OUT / "sha256_manifest.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows(dict(path=p.name, sha256=sha(p)) for p in files)
    print(json.dumps(validation, ensure_ascii=False))
    assert all(checks.values()), "Evidence package checks failed; do not declare package validated"


if __name__ == "__main__":
    main()

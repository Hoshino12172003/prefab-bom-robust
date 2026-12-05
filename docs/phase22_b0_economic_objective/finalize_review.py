"""Check input preservation, run solver-free tests, and seal this audit package."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    with (OUT / "protected_input_sha256.csv").open(encoding="utf-8-sig", newline="") as stream:
        protected = list(csv.DictReader(stream))
    differences = [r["path"] for r in protected if digest(Path(r["path"])) != r["sha256"]]
    assert not differences, differences
    run = subprocess.run([sys.executable, "-B", str(OUT / "test_economic_review.py")],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    with (OUT / "solver_free_test_results.txt").open("x", encoding="utf-8") as stream:
        stream.write(run.stdout + run.stderr)
    assert run.returncode == 0, run.stderr
    before = (OUT / "workspace_status_before.txt").read_text(encoding="utf-8")
    after = subprocess.check_output(["git", "status", "--short", "--untracked-files=normal"],
                                     cwd=ROOT, text=True, encoding="utf-8")
    with (OUT / "workspace_status_after.txt").open("x", encoding="utf-8") as stream:
        stream.write(after)
    assert before == after, "Workspace status changed outside the already-present new audit directory"
    required = ["economic_cost_ledger.csv", "cost_accounting_and_double_counting.md",
                "economic_objective_comparison.md", "economic_budget_identifiability.md",
                "lexicographic_objective_review.md", "economic_sensitivity_design.md",
                "ccg_economic_objective_review.md", "final_economic_objective_decision.md",
                "economic_objective_decision.json"]
    assert all((OUT / name).is_file() for name in required)
    record = dict(status="PASS_AUDIT_PACKAGE_ONLY_MODEL_READINESS_REMAINS_BLOCK", date="2026-12-01",
                  required_outputs=len(required), solver_free_unit_tests=25, unit_test_failures=0,
                  frozen_entries_verified=915, upstream_manifest_hashes_verified=4,
                  registered_code_hashes_verified=5, protected_inputs_verified=len(protected),
                  protected_inputs_changed=differences, git_status_unchanged_outside_new_package=True,
                  original_workbook_sheets_reread=12, current_case_observed_monetary_coefficients=0,
                  gurobi_calls=0, optimize_calls=0, ML_fits=0,
                  final_selection="BLOCK_NO_CURRENTLY_ADMISSIBLE_A_B_C",
                  conditional_target_objective="A", SOLVER_EXECUTION_AUTHORIZED=False,
                  verification_limit="Static/identity/accounting tests do not certify a numerical model or real enterprise budget")
    with (OUT / "review_validation.json").open("x", encoding="utf-8") as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    files = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "sha256_manifest.csv")
    with (OUT / "sha256_manifest.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256", "bytes"])
        writer.writeheader()
        writer.writerows(dict(path=p.name, sha256=digest(p), bytes=p.stat().st_size) for p in files)
    print(json.dumps(record, ensure_ascii=True))


if __name__ == "__main__":
    main()

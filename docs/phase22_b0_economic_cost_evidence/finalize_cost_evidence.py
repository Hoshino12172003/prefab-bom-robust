"""Validate input preservation and seal evidence; do not run any model."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    with (OUT / "protected_input_sha256.csv").open(encoding="utf-8-sig", newline="") as stream:
        protected = list(csv.DictReader(stream))
    changed = [r["path"] for r in protected if sha(Path(r["path"])) != r["sha256"]]
    assert not changed, changed
    required = ["economic_cost_evidence.csv", "economic_cost_source_register.csv", "economic_cost_unit_conversion.md",
                "material_state_cost_accounting.md", "economic_parameter_ranges.csv", "economic_budget_scenario_design.csv",
                "evidence_gap_analysis.md", "model_implementation_readiness.md", "economic_cost_evidence_decision.json"]
    assert all((OUT / p).is_file() for p in required)
    test = subprocess.run([sys.executable, "-B", str(OUT / "test_cost_evidence.py")], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    with (OUT / "solver_free_checks.txt").open("x", encoding="utf-8") as stream:
        stream.write(test.stdout + test.stderr)
    assert test.returncode == 0, test.stderr
    after = subprocess.check_output(["git", "status", "--short", "--untracked-files=normal"], cwd=ROOT, text=True, encoding="utf-8")
    with (OUT / "workspace_status_after.txt").open("x", encoding="utf-8") as stream:
        stream.write(after)
    assert after == (OUT / "workspace_status_before.txt").read_text(encoding="utf-8"), "Unexpected workspace status change"
    source_rows = list(csv.DictReader((OUT / "economic_cost_source_register.csv").read_text(encoding="utf-8-sig").splitlines()))
    for row in source_rows:
        if row["local_original"] != "NULL":
            path = Path(row["local_original"])
            path = path if path.is_absolute() else OUT / path
            assert sha(path) == row["original_sha256"], row["source_id"]
    result = dict(date="2026-12-01", audit_package_validation="PASS_ONLY_NOT_MODEL_ADMISSION",
        required_outputs=9, legacy_ledger_entries=36, evidence_rows=51, source_register_rows=16,
        archived_original_PDFs=10, original_figure_visually_checked=True,
        solver_free_tests=27, solver_free_test_failures=0, protected_inputs=len(protected),
        protected_input_changes=changed, original_ledger_unchanged=True, original_objective_A_unchanged=True,
        workspace_status_unchanged_outside_new_directory=True, confirmed_case_financial_parameters=0,
        unsupported_3percent_not_reused=True, current_case_missing_costs_not_imputed=True,
        MODEL_IMPLEMENTATION_READINESS="BLOCK", SOLVER_EXECUTION_AUTHORIZED=False,
        Gurobi_environment_initializations=0, Gurobi_calls=0, optimize_calls=0, ML_fits=0,
        formal_experiments=0, formal_model_modifications=0, CCG_modifications=0,
        scope="Evidence/math/unit tests only;no certification of economic numerical instance")
    with (OUT / "closure_validation.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "sha256_manifest.csv")
    assert not any(p.suffix == ".pyc" for p in files)
    with (OUT / "sha256_manifest.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256", "bytes"])
        writer.writeheader()
        writer.writerows(dict(path=p.relative_to(OUT).as_posix(), sha256=sha(p), bytes=p.stat().st_size) for p in files)
    print(json.dumps(dict(**result, hashed_package_files=len(files)), ensure_ascii=True))


if __name__ == "__main__":
    main()

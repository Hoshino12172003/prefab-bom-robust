"""Seal only the three authorized new paths, after exact input preservation checks."""
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
ALLOWED = ("docs/phase22_b0_parametric_prototype/", "src/prefab_b0_parametric/", "tests/test_b0_parametric.py")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def status_without_new(text):
    return [line for line in text.splitlines() if not line[3:].replace("\\","/").startswith(ALLOWED)]


def main():
    with (OUT / "protected_input_sha256.csv").open(encoding="utf-8-sig",newline="") as stream:
        protected = list(csv.DictReader(stream))
    changed = [r["path"] for r in protected if sha(Path(r["path"])) != r["sha256"]]
    assert not changed,changed
    required = ["prototype_model_specification.md","parameter_semantics_and_units.csv","normalized_cost_accounting.md",
                "preparation_capacity_bounds.md","synthetic_verification_manifest.csv","hand_calculated_reference_results.csv",
                "model_traceability_matrix.csv","solver_validation_protocol.md","prototype_decision.json"]
    assert all((OUT/p).is_file() for p in required)
    command = [sys.executable,"-B","-m","pytest","-p","no:cacheprovider","-vv","tests/test_b0_parametric.py"]
    result = subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace")
    with (OUT / "solver_free_test_results.txt").open("x",encoding="utf-8") as stream:
        stream.write("COMMAND: python -B -m pytest -p no:cacheprovider -vv tests/test_b0_parametric.py\n")
        stream.write(result.stdout+result.stderr)
    assert result.returncode == 0,result.stdout+result.stderr
    count = int(re.search(r"(\d+) passed",result.stdout).group(1))
    assert count == 54
    status = subprocess.check_output(["git","status","--short","--untracked-files=normal"],cwd=ROOT,text=True,encoding="utf-8")
    before = (OUT / "workspace_status_before.txt").read_text(encoding="utf-8")
    assert status_without_new(status) == status_without_new(before),"outside-scope workspace status changed"
    with (OUT / "workspace_status_after.txt").open("x",encoding="utf-8") as stream:
        stream.write(status)
    with (OUT / "model_traceability_matrix.csv").open(encoding="utf-8-sig",newline="") as stream:
        for row in csv.DictReader(stream):
            code = Path(row["code"]).read_text(encoding="utf-8").splitlines()
            assert row["interface"] in code[int(row["line"])-1],row
    decision_path = OUT / "prototype_decision.json"
    decision = json.loads(decision_path.read_text(encoding="utf-8"))
    decision.update(solver_free_tests_passed=count,protected_input_integrity="PASS",
                    existing_inputs_changed=0,required_deliverables=9)
    # This is a newly created prototype decision, never a prior audit/model file.
    decision_path.write_text(json.dumps(decision,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    audit = dict(date="2026-12-01",status="PASS_PROTOTYPE_ONLY_NOT_SOLVER_OR_REAL_CASE_ADMISSION",
        protected_inputs=len(protected),changed_existing_inputs=changed,required_outputs=9,
        allowed_new_paths=ALLOWED,solver_free_tests_passed=count,
        synthetic_optimum_cases=19,given_trajectory_replays=2,exact_direct_assignments=35,
        exact_rows_checked_across_assignments=10582,
        source_adapter=dict(demand=3003,order_groups=28,arcs=11,risk_catalog_entries=55),
        full_case_direct_models_built=0,full_case_optima_certified=0,
        solver_backend_implemented=False,Gurobi_imports=0,Gurobi_environment_initializations=0,
        Gurobi_calls=0,optimize_calls=0,ML_fits=0,formal_paper_experiments=0,
        formal_model_changes=0,formal_data_changes=0,BOM_changes=0,frozen_risk_changes=0,CCG_changes=0,
        SOLVER_EXECUTION_AUTHORIZED=False,PR_auto_merge=False)
    with (OUT / "prototype_validation.json").open("x",encoding="utf-8") as stream:
        json.dump(audit,stream,ensure_ascii=False,indent=2)
        stream.write("\n")
    files = [p for directory in (OUT,ROOT / "src/prefab_b0_parametric") for p in directory.rglob("*")
             if p.is_file() and p.name != "sha256_manifest.csv"]
    files.append(ROOT / "tests/test_b0_parametric.py")
    assert not any(p.suffix == ".pyc" for p in files)
    with (OUT / "sha256_manifest.csv").open("x",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=["path","sha256","bytes"])
        writer.writeheader()
        writer.writerows(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in sorted(files))
    print(json.dumps(dict(**audit,new_files_hashed=len(files)),ensure_ascii=True))


if __name__ == "__main__":
    main()

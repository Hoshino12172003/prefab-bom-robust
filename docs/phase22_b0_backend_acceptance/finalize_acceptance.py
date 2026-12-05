"""Close acceptance with protected-file, protocol-identity and mock-test checks."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
sys.path.insert(0, str(ROOT / "src"))
from prefab_b0_parametric.backend.mapping import backend_code_identity, compile_model, identity


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_json(name, value):
    with (OUT / name).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)


def main():
    protected = read_csv(OUT / "protected_input_sha256.csv")
    assert len(protected) == 11766
    for record in protected:
        assert sha(Path(record["path"])) == record["sha256"], record["path"]
    required = [
        "independent_prototype_acceptance.md", "mathematical_constraint_audit.csv",
        "direct_milp_backend_specification.md", "solver_variable_constraint_mapping.csv",
        "lexicographic_validation_protocol.md", "optimal_set_validation_protocol.md",
        "static_A_vs_B0_equivalence_review.md", "synthetic_solver_task_manifest.csv",
        "solver_execution_config.json", "backend_acceptance_decision.json",
    ]
    assert all((OUT / name).is_file() for name in required)
    tasks = read_csv(OUT / "synthetic_solver_task_manifest.csv")
    packets = json.loads((OUT / "frozen_solver_inputs.json").read_text(encoding="utf-8"))
    config = json.loads((OUT / "solver_execution_config.json").read_text(encoding="utf-8"))
    auth = json.loads((OUT / "execution_authorization.json").read_text(encoding="utf-8"))
    assert len(tasks) == len(packets) == 19
    assert auth["execution_authorized"] is False and config["default_execution_authorized"] is False
    assert auth["solver_config_sha256"] == identity(config)
    assert auth["backend_code_sha256"] == backend_code_identity()
    for task, packet in zip(tasks, packets):
        assert task["task_id"] == packet["task_id"]
        assert compile_model(packet["original_model"])["model_sha256"] == task["model_sha256"]
        assert identity(packet["input"]) == task["input_sha256"]
        assert identity(packet["expected"]) == task["independent_reference_sha256"]
        assert auth["allowed_reference_sha256"][task["model_sha256"]] == identity(packet["expected"])
        assert task["backend_code_sha256"] == backend_code_identity()
    run = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q",
         "tests/test_b0_parametric.py", "tests/test_b0_backend.py"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    with (OUT / "solver_free_and_mock_tests.txt").open("x", encoding="utf-8") as stream:
        stream.write(run.stdout + run.stderr)
    assert run.returncode == 0 and "163 passed" in run.stdout, run.stdout + run.stderr
    for record in protected:
        assert sha(Path(record["path"])) == record["sha256"], record["path"]
    status = subprocess.check_output(
        ["git", "status", "--short", "--untracked-files=normal"], cwd=ROOT, text=True, encoding="utf-8")
    with (OUT / "workspace_status_after.txt").open("x", encoding="utf-8") as stream:
        stream.write(status)
    before = (OUT / "workspace_status_before.txt").read_text(encoding="utf-8")
    tracked_before = sorted(line for line in before.splitlines() if not line.startswith("??"))
    tracked_after = sorted(line for line in status.splitlines() if not line.startswith("??"))
    assert tracked_before == tracked_after
    baseline = json.loads((OUT / "baseline_identity.json").read_text(encoding="utf-8"))
    assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() == baseline["HEAD"]
    validation = dict(
        protected_files_verified=len(protected), protected_hash_changes=0,
        required_deliverables=len(required), original_tasks=19, protocol_identities_valid=True,
        original_tests=54, added_tests=109, total_tests_passed=163,
        real_Gurobi_imports=0, real_Gurobi_API_calls=0, real_optimize_calls=0,
        other_solver_calls=0, ML_fits=0, real_environment_verified=False,
        execution_authorized=False, preexisting_tracked_changes_preserved=True,
        real_case_calibration="BLOCK", formal_paper_experiments="BLOCK",
        stop_state="READY_FOR_HUMAN_ACCEPTANCE_AND_SEPARATE_SOLVER_AUTHORIZATION")
    write_json("acceptance_validation.json", validation)
    decision_path = OUT / "backend_acceptance_decision.json"
    decision = json.loads(decision_path.read_text(encoding="utf-8"))
    decision.update(total_tests_passed=163, original_tests_passed=54, added_tests_passed=109,
                    final_protected_hash_changes=0, final_protocol_identity_check="PASS")
    decision_path.write_text(json.dumps(decision, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sources = [ROOT / "src/prefab_b0_parametric/independent_reference.py",
               ROOT / "src/prefab_b0_parametric/static_a.py", ROOT / "tests/test_b0_backend.py"]
    sources += sorted((ROOT / "src/prefab_b0_parametric/backend").glob("*.py"))
    sources += sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "sha256_manifest.csv")
    with (OUT / "sha256_manifest.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows(dict(path=p.relative_to(ROOT).as_posix(), sha256=sha(p)) for p in sources)
    assert "gurobipy" not in sys.modules
    print(json.dumps(validation, ensure_ascii=False))


if __name__ == "__main__":
    main()

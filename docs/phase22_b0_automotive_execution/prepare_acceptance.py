"""Freeze all pre-existing inputs before automotive backend development."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PREV = ROOT / "docs/phase22_b0_mechanism_pilot"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    protected = {r["path"]:r["sha256"] for r in rows(PREV / "protected_input_sha256.csv")}
    assert len(protected) == 17605
    for row in rows(PREV / "sha256_manifest.csv"):
        protected[str(ROOT / row["path"])] = row["sha256"]
    protected[str(PREV / "sha256_manifest.csv")] = sha(PREV / "sha256_manifest.csv")
    for path,expected in protected.items():
        assert sha(Path(path)) == expected,path
    decision = json.loads((PREV / "mechanism_pilot_decision.json").read_text(encoding="utf-8"))
    assert [decision[k] for k in ("total_solver_free_tests_passed","planned_optimization_tasks","planned_fixed_evaluations",
        "planned_conditional_joint_set_diagnostics","planned_routine_optimizer_calls","planned_maximum_optimize_calls")] == [189,66,220,3,1036,1420]
    assert decision["SOLVER_EXECUTION_AUTHORIZED"] is False
    run = subprocess.run([sys.executable,"-B","-m","pytest","-p","no:cacheprovider","-q",
        "tests/test_b0_parametric.py","tests/test_b0_backend.py","tests/test_b0_mechanism_adapter.py"],
        cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace")
    (OUT / "baseline_189_tests.txt").write_text(run.stdout+run.stderr,encoding="utf-8")
    assert run.returncode == 0 and "189 passed" in run.stdout
    with (OUT / "protected_input_sha256.csv").open("x",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=["path","sha256"]);writer.writeheader()
        writer.writerows(dict(path=p,sha256=h) for p,h in sorted(protected.items()))
    head = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    assert head == "02143f46cab6e6a173a0f495e21b20d21311096f"
    (OUT / "workspace_status_before.txt").write_text(subprocess.check_output(["git","status","--short"],cwd=ROOT,text=True,encoding="utf-8"),encoding="utf-8")
    baseline = dict(HEAD=head,previous_protected_files=17605,total_protected_files=len(protected),tests=189,
        synthetic_instances=19,fixed_trajectories=2,historical_models=76,historical_optimize_calls=2621,
        frozen_optimization_tasks=66,fixed_evaluations=220,conditional_faces=3,baseline_hash_changes=0,
        Gurobi_imports=0,optimize_calls=0)
    (OUT / "baseline_identity.json").write_text(json.dumps(baseline,indent=2),encoding="utf-8")
    print(json.dumps(baseline))


if __name__ == "__main__":
    main()

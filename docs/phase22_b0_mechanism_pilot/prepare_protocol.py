"""Read-only identity gate for mechanism protocol design; no solver imports."""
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


def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def write_json(name,value):
    (OUT / name).write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str)+"\n",encoding="utf-8")


def csv_out(name,records):
    with (OUT / name).open("w",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def main():
    prev = ROOT / "docs/phase22_b0_synthetic_solver_validation"
    protected = {r["path"]:r["sha256"] for r in read_csv(prev / "protected_input_sha256.csv")}
    assert len(protected) == 11802
    for row in read_csv(prev / "sha256_manifest.csv"):
        protected[str(ROOT / row["path"])] = row["sha256"]
    protected[str(prev / "sha256_manifest.csv")] = sha(prev / "sha256_manifest.csv")
    for path,expected in protected.items():
        assert sha(Path(path)) == expected,path
    dec = json.loads((prev / "synthetic_solver_validation_decision.json").read_text(encoding="utf-8"))
    assert [dec[k] for k in ("original_instances_passed","given_trajectories_passed","completed_model_tasks","total_actual_optimizer_calls")] == [19,2,76,2621]
    assert dec["protected_hash_changes"] == 0 and dec["FORMAL_SOLVER_EXECUTION_AUTHORIZED"] is False
    assert json.loads((prev / "scoped_solver_authorization.json").read_text(encoding="utf-8"))["execution_authorized"] is False
    head = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    assert head == "02143f46cab6e6a173a0f495e21b20d21311096f"
    csv_out("protected_input_sha256.csv",[dict(path=p,sha256=h) for p,h in sorted(protected.items())])
    (OUT / "workspace_status_before.txt").write_text(subprocess.check_output(["git","status","--short"],cwd=ROOT,text=True,encoding="utf-8"),encoding="utf-8")
    checks = dict(HEAD=head,previous_protected_files=11802,total_protected_files=len(protected),
        original_instances=19,fixed_trajectories=2,model_tasks=76,previous_optimizer_calls=2621,
        V15_R1=json.loads(next(r for r in read_csv(prev / "task_execution_manifest.csv") if r["task_id"] == "V15__P1")["R1_policies"]),
        V21_service=json.loads((prev / "solver_artifacts/V21__P2/result.json").read_text(encoding="utf-8"))["service_scaled"],
        protected_changes=0,current_task_gurobi_imports=0,current_task_optimize_calls=0)
    write_json("baseline_verification.json",checks)
    print(json.dumps(checks))


if __name__ == "__main__":
    main()

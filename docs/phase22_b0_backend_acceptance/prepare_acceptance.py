"""Verify the actual prior package before any backend development."""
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


def rows(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    prev = ROOT / "docs/phase22_b0_parametric_prototype"
    protected = {r["path"]:r["sha256"] for r in rows(prev / "protected_input_sha256.csv")}
    assert len(protected) == 11734
    for path,expected in protected.items():
        assert sha(Path(path)) == expected,path
    package = rows(prev / "sha256_manifest.csv")
    assert len(package) == 31
    for record in package:
        path = ROOT / record["path"]
        assert sha(path) == record["sha256"],path
        protected[str(path)] = record["sha256"]
    protected[str(prev / "sha256_manifest.csv")] = sha(prev / "sha256_manifest.csv")
    for path in list(prev.iterdir()) + list((ROOT / "src/prefab_b0_parametric").glob("*.py")):
        if path.is_file():
            path.read_text(encoding="utf-8-sig")
    run = subprocess.run([sys.executable,"-B","-m","pytest","-p","no:cacheprovider","-vv","tests/test_b0_parametric.py"],
                         cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace")
    with (OUT / "baseline_54_tests.txt").open("x",encoding="utf-8") as stream:
        stream.write(run.stdout+run.stderr)
    assert run.returncode == 0 and "54 passed" in run.stdout
    with (OUT / "protected_input_sha256.csv").open("x",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=["path","sha256"])
        writer.writeheader()
        writer.writerows(dict(path=p,sha256=h) for p,h in sorted(protected.items()))
    with (OUT / "workspace_status_before.txt").open("x",encoding="utf-8") as stream:
        stream.write(subprocess.check_output(["git","status","--short","--untracked-files=normal"],cwd=ROOT,text=True,encoding="utf-8"))
    baseline = dict(HEAD=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        previous_protected_inputs=11734,protected_inputs=len(protected),prior_package_files=31,baseline_tests=54,
        original_instance_rows=19,given_trajectories=2,previous_witnesses=35,previous_exact_row_checks=10582,
        prototype_core_modifications=0,Gurobi_imports=0,optimize_calls=0,
        prior_math_review="Pending independent reference rerun;previous summary alone not accepted")
    with (OUT / "baseline_identity.json").open("x",encoding="utf-8") as stream:
        json.dump(baseline,stream,ensure_ascii=False,indent=2)
    print(json.dumps(baseline))


if __name__ == "__main__":
    main()

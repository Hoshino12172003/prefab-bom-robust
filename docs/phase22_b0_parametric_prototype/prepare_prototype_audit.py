"""Freeze existing inputs before independent prototype development."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
NEW = ("docs/phase22_b0_parametric_prototype/", "src/prefab_b0_parametric/", "tests/test_b0_parametric.py")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    previous = ROOT / "docs/phase22_b0_economic_cost_evidence"
    protected = {r["path"]:r["sha256"] for r in rows(previous / "protected_input_sha256.csv")}
    for row in rows(previous / "sha256_manifest.csv"):
        assert sha(previous / row["path"]) == row["sha256"]
    for path in previous.rglob("*"):
        if path.is_file():
            protected[str(path)] = sha(path)
    for p, expected in protected.items():
        assert sha(Path(p)) == expected, p
    files = subprocess.check_output(["rg", "--files", "--hidden", "-g", "!.git/**"], cwd=ROOT, text=True, encoding="utf-8").splitlines()
    count = size = 0
    for rel in files:
        rel = rel.replace("\\", "/")
        if rel.startswith(NEW):
            continue
        p = ROOT / rel
        protected[str(p)] = sha(p)
        count += 1
        size += p.stat().st_size
    with (OUT / "protected_input_sha256.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows(dict(path=p, sha256=h) for p,h in sorted(protected.items()))
    with (OUT / "workspace_status_before.txt").open("x", encoding="utf-8") as stream:
        stream.write(subprocess.check_output(["git", "status", "--short", "--untracked-files=normal"], cwd=ROOT, text=True, encoding="utf-8"))
    names = ["phase22_b0_free_timing", "phase22_b0_economic_objective", "phase22_b0_economic_cost_evidence",
             "phase22_b0_parametric_design", "phase22_model_extension_design", "phase22_b0_jit_identifiability", "phase22_model_audit"]
    read = []
    for name in names:
        for path in (ROOT / "docs" / name).glob("*"):
            if path.suffix in (".md", ".csv", ".json"):
                path.read_text(encoding="utf-8-sig")
                read.append(str(path.relative_to(ROOT)))
    assert len(rows(ROOT / "docs/phase22_b0_economic_objective/economic_cost_ledger.csv")) == 36
    assert len(rows(previous / "economic_cost_evidence.csv")) == 51
    sys.path.insert(0,str(ROOT / "src"))
    from prefab_v25.source import load_tables, compile_network
    tables = load_tables(ROOT.parent / "2020_dataset_OfAutomotiveProductionNetwork.xlsb")
    network, _ = compile_network(tables)
    baseline = dict(HEAD=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        protected_inputs=len(protected), repository_files_hashed=count, repository_bytes_hashed=size,
        exclusions="Git internals and the three new output paths;rg-visible hidden/nonignored repository files",
        design_files_read=read, source_sheets=len(tables), source_nodes=len(tables["nodes"]), source_arcs=len(network.arcs),
        source_BOM_rows=len(tables["BOM"]), cost_ledger_rows=36, cost_evidence_rows=51, solver_imports=0)
    assert "gurobipy" not in sys.modules
    with (OUT / "baseline_identity.json").open("x", encoding="utf-8") as stream:
        json.dump(baseline,stream,ensure_ascii=False,indent=2)
    print(json.dumps({k:baseline[k] for k in ("protected_inputs","repository_files_hashed","repository_bytes_hashed","solver_imports")}))


if __name__ == "__main__":
    main()

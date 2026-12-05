"""Snapshot prior inputs and re-read original tables without importing a solver."""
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
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    prev = ROOT / "docs/phase22_b0_economic_objective"
    protected = {r["path"]: r["sha256"] for r in rows(prev / "protected_input_sha256.csv")}
    for row in rows(prev / "sha256_manifest.csv"):
        assert sha(prev / row["path"]) == row["sha256"], row["path"]
    protected.update({str(p): sha(p) for p in prev.iterdir() if p.is_file()})
    for path, expected in protected.items():
        assert sha(Path(path)) == expected, path
    with (OUT / "protected_input_sha256.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows(dict(path=p, sha256=h) for p, h in sorted(protected.items()))
    with (OUT / "workspace_status_before.txt").open("x", encoding="utf-8") as stream:
        stream.write(subprocess.check_output(["git", "status", "--short", "--untracked-files=normal"],
                                            cwd=ROOT, encoding="utf-8", text=True))
    sys.path.insert(0, str(ROOT / "src"))
    from prefab_v25.source import HEADERS, load_tables, compile_network
    workbook = ROOT.parent / "2020_dataset_OfAutomotiveProductionNetwork.xlsb"
    tables = load_tables(workbook)
    network, _ = compile_network(tables)
    ledger = rows(prev / "economic_cost_ledger.csv")
    assert len(ledger) == len({r["parameter_id"] for r in ledger}) == 36
    for row in ledger:
        file = Path(row["original_source"])
        if not file.is_absolute():
            file = ROOT / file
        assert sha(file) == row["source_sha256"], row["parameter_id"]
    # Read actual source content, not only the previous conclusions.
    source_files = {r["original_source"] for r in ledger if not r["original_source"].endswith(".xlsb")}
    for name in source_files:
        rows(ROOT / name)
    for path in prev.glob("*.md"):
        path.read_text(encoding="utf-8")
    raw = dict(date="2026-12-01", HEAD=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
               branch=subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
               protected_inputs=len(protected), ledger_rows=36, original_ledger_source_hashes_verified=36,
               workbook_sha256=sha(workbook), sheets={k:dict(rows=len(v), columns=HEADERS[k]) for k,v in tables.items()},
               operations=tables["operations"], inventory_rows=tables["initial_inventories"],
               arc_rows=tables["arcs"], network_nodes=len(tables["nodes"]), network_arcs=len(network.arcs),
               original_financial_fields=[], source_period_duration_in_days=None,
               kit_energy_kWh=None, actual_budget=None, actual_financial_costs=None,
               objective_A_retained=True, optimizer_imports=0, optimize_calls=0, ML_fits=0)
    assert "gurobipy" not in sys.modules
    with (OUT / "baseline_reinspection.json").open("x", encoding="utf-8") as stream:
        json.dump(raw, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({k:raw[k] for k in ("HEAD", "protected_inputs", "ledger_rows", "original_ledger_source_hashes_verified", "optimizer_imports")}))


if __name__ == "__main__":
    main()

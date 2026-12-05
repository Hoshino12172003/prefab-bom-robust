"""Restore frozen identity without importing a model or solver."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    previous = ROOT / "docs/phase22_b0_opportunity_calendar"
    protected = {}
    for row in rows(previous / "protected_input_sha256.csv"):
        path = Path(row["path"])
        assert sha(path) == row["sha256"], path
        protected[str(path)] = row["sha256"]
    for row in rows(previous / "sha256_manifest.csv"):
        assert sha(previous / row["path"]) == row["sha256"], row["path"]
    for path in previous.iterdir():
        if path.is_file():
            protected[str(path)] = sha(path)
    names = ("phase22_b0_opportunity_calendar", "phase22_b0_jit_identifiability", "phase22_b0_parametric_design",
             "phase22_b0_industry_evidence", "phase22_model_extension_design", "phase22_model_audit")
    read_count = 0
    for name in names:
        for path in (ROOT / "docs" / name).iterdir():
            if path.suffix in (".md", ".csv", ".json"):
                path.read_text(encoding="utf-8-sig")
                read_count += 1
    frozen = ROOT / "artifacts/v25_phase22_20261110_222857"
    audit = json.loads((frozen / "audit.json").read_text(encoding="utf-8"))
    entries = 0
    for manifest in [frozen / "sha256_manifest.csv", *(ROOT / p for p in audit["frozen_input_manifests"])]:
        for row in rows(manifest):
            assert sha(ROOT / row["path"]) == row["sha256"], row["path"]
            entries += 1
    assert entries == 915
    for path, metadata in audit["frozen_input_manifests"].items():
        assert sha(ROOT / path) == metadata["sha256"]
    for path, expected in audit["unchanged_code_sha256"].items():
        assert sha(Path(path)) == expected
    with (OUT / "protected_input_sha256.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows(dict(path=p, sha256=h) for p, h in sorted(protected.items()))
    (OUT / "workspace_status_before.txt").write_text(subprocess.check_output(
        ["git", "status", "--short", "--untracked-files=normal"], cwd=ROOT, text=True, encoding="utf-8"), encoding="utf-8")
    sys.path.insert(0, str(ROOT / "src"))
    from prefab_v25.source import load_tables, compile_network
    from prefab_v25.data import COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC, PACK
    workbook = next(Path(p) for p in protected if p.endswith(".xlsb"))
    tables = load_tables(workbook)
    network, _ = compile_network(tables)
    arcs = {a.key: a for a in network.arcs}
    leads = [arcs[a].lead for a in (COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC)]
    profiles = rows(frozen / "formal_managerial_scenario_grid.csv")
    assert leads == [20, 1, 1] and len(profiles) == 55 and "gurobipy" not in sys.modules
    state = dict(branch=subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
                 HEAD=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                 frozen_directory=str(frozen), frozen_entries=entries, upstream_manifest_hashes=4, code_hashes=5,
                 protected_files=len(protected), prior_six_folders_read=6, prior_text_tables_json_read=read_count,
                 previous_calendar_package_sha256="PASS", source_xlsb_sha256=sha(workbook),
                 sheets=len(tables), nodes=len(tables["nodes"]), arcs=len(network.arcs), bom_rows=len(tables["BOM"]),
                 battery_recipe=list(arcs[PRODUCTION_ARC].recipes[PACK]), lead_periods=leads,
                 source_vins=28000, bev_demand=3003, bev_groups=28, frozen_profiles=55,
                 reveal="0- qualified receipts precede tau0; relative post1..14", cross_version_inputs_used=False,
                 formal_current_objective="max worst service only; no pre-period flows or holding cost implemented",
                 current_case_receipt_qualification_time="UNKNOWN; qualified-arrival convention is a model assumption",
                 gurobi_imports=0, optimize_calls=0)
    assert state["HEAD"] == audit["git_sha"]
    with (OUT / "baseline_identity.json").open("x", encoding="utf-8") as stream:
        json.dump(state, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(state, ensure_ascii=True))


if __name__ == "__main__":
    main()

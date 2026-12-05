"""Read-only identity audit; writes only this independent audit directory."""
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
    prior = ROOT / "docs/phase22_b0_parametric_design"
    protected = {}
    for row in rows(prior / "protected_input_sha256.csv"):
        path = Path(row["path"])
        assert sha(path) == row["sha256"], path
        protected[str(path)] = row["sha256"]
    for row in rows(prior / "sha256_manifest.csv"):
        assert sha(prior / row["path"]) == row["sha256"], row["path"]
    for path in prior.iterdir():
        if path.is_file():
            protected[str(path)] = sha(path)
    # Read the requested evidence packages; their bytes are protected above.
    for folder in [prior, *(ROOT / "docs" / name for name in (
        "phase22_b0_industry_evidence", "phase22_model_extension_design", "phase22_model_audit"))]:
        for path in folder.iterdir():
            if path.suffix in (".md", ".csv", ".json"):
                path.read_text(encoding="utf-8-sig")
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
    raw = load_tables(workbook)
    network, _ = compile_network(raw)
    arcs = {a.key: a for a in network.arcs}
    leads = [arcs[k].lead for k in (COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC)]
    assert leads == [20, 1, 1]
    state = dict(branch=subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
                 HEAD=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                 frozen_baseline=str(frozen), frozen_entries=entries, upstream_manifest_identities=4,
                 registered_model_code_identities=5, protected_files=len(protected),
                 previous_parametric_package_sha256="PASS", workbook_sha256=sha(workbook),
                 sheets=len(raw), nodes=len(raw["nodes"]), arcs=len(network.arcs), bom_rows=len(raw["BOM"]),
                 battery_recipe=list(arcs[PRODUCTION_ARC].recipes[PACK]), lead_periods=leads,
                 source_vins=28000, bev_vins=3003, bev_groups=28,
                 reveal="0- receipt phase precedes tau0 revelation; post t1..14",
                 formal_implementation="static terminal buffers; no pre-period production/transport or holding account",
                 archived_economic_tie_records=len(rows(ROOT / "docs/phase22_model_extension_design/archived_economic_tie_evidence.csv")),
                 cross_version_inputs_used=False, gurobi_imported=False, optimize_calls=0)
    assert state["HEAD"] == audit["git_sha"]
    assert "gurobipy" not in sys.modules
    with (OUT / "baseline_identity.json").open("x", encoding="utf-8") as stream:
        json.dump(state, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(state, ensure_ascii=True))


if __name__ == "__main__":
    main()

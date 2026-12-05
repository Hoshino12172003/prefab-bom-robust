"""Read-only restoration for the opportunity-calendar evidence audit."""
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
    previous = ROOT / "docs/phase22_b0_jit_identifiability"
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
    for name in ("phase22_b0_jit_identifiability", "phase22_b0_parametric_design",
                 "phase22_b0_industry_evidence", "phase22_b0_data_feasibility"):
        for path in (ROOT / "docs" / name).iterdir():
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
    for path, value in audit["unchanged_code_sha256"].items():
        assert sha(Path(path)) == value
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
    assert [arcs[a].lead for a in (COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC)] == [20, 1, 1]
    industry = ROOT / "docs/phase22_b0_industry_evidence"
    sources = json.loads((industry / "source_registry.json").read_text(encoding="utf-8"))
    evidence = rows(industry / "evidence_quality_and_transferability.csv")
    parameters = rows(ROOT / "docs/phase22_b0_data_feasibility/b0_parameter_source_register.csv")
    assert len(sources) == 18 and len(evidence) == 23 and len(parameters) == 42
    assert all(r["source_id"] in sources for r in evidence)
    state = dict(branch=subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
                 HEAD=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                 frozen_baseline=str(frozen), frozen_entries=entries, upstream_manifests=4, registered_code_hashes=5,
                 protected_files=len(protected), old_jit_package_hashes="PASS", workbook_sha256=sha(workbook),
                 source_sheet_count=len(tables), nodes=len(tables["nodes"]), arcs=len(network.arcs), bom_rows=len(tables["BOM"]),
                 battery_recipe=list(arcs[PRODUCTION_ARC].recipes[PACK]), lead_periods=[20, 1, 1],
                 structural_breakpoints=[20, 21, 22], source_vins=28000, bev_vins=3003, bev_groups=28,
                 preparation_capacity_source_rows=sum(int(t) < 61 for _, _, t, _ in tables["capacity_at_arc"]),
                 reveal="0- receipt before tau0; post1..14", old_source_records=18, old_evidence_records=23,
                 original_parameter_records=42, current_case_enterprise_identity="NOT_VERIFIED",
                 current_case_calendar_recovered=False, cross_version_inputs_used=False,
                 gurobi_imported="gurobipy" in sys.modules, optimize_calls=0)
    assert state["HEAD"] == audit["git_sha"] and state["gurobi_imported"] is False
    with (OUT / "baseline_identity.json").open("x", encoding="utf-8") as stream:
        json.dump(state, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(state, ensure_ascii=True))


if __name__ == "__main__":
    main()

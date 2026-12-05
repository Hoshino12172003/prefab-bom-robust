"""Read-only baseline verification and arithmetic for this research design."""
import csv
import hashlib
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
FROZEN = ROOT / "artifacts/v25_phase22_20261110_222857"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(name, value):
    with (OUT / name).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main():
    frozen = json.loads((FROZEN / "audit.json").read_text(encoding="utf-8"))
    verified = 0
    for manifest in [FROZEN / "sha256_manifest.csv", *(ROOT / p for p in frozen["frozen_input_manifests"])]:
        for row in rows(manifest):
            assert digest(ROOT / row["path"]) == row["sha256"], row["path"]
            verified += 1
    assert verified == 915
    for path, metadata in frozen["frozen_input_manifests"].items():
        assert digest(ROOT / path) == metadata["sha256"]
    for path, expected in frozen["unchanged_code_sha256"].items():
        assert digest(Path(path)) == expected
    folders = [ROOT / "docs" / name for name in (
        "phase22_model_audit", "phase22_model_extension_design",
        "phase22_b0_data_feasibility", "phase22_b0_industry_evidence")]
    for folder in folders:
        name = "audit_output_sha256_manifest.csv" if folder.name == "phase22_model_audit" else "sha256_manifest.csv"
        for row in rows(folder / name):
            assert digest(folder / row["path"]) == row["sha256"], str(folder / row["path"])
    protected = {}
    for row in rows(folders[-1] / "protected_input_sha256.csv"):
        path = Path(row["path"])
        assert digest(path) == row["sha256"], path
        protected[str(path)] = row["sha256"]
    for folder in folders:
        for path in folder.iterdir():
            if path.is_file():
                protected[str(path)] = digest(path)
                if path.suffix in (".md", ".csv", ".json"):
                    path.read_text(encoding="utf-8-sig")
    with (OUT / "protected_input_sha256.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows(dict(path=p, sha256=h) for p, h in sorted(protected.items()))
    (OUT / "workspace_status_before.txt").write_text(subprocess.check_output(
        ["git", "status", "--short", "--untracked-files=normal"], cwd=ROOT, text=True, encoding="utf-8"), encoding="utf-8")
    sys.path.insert(0, str(ROOT / "src"))
    from prefab_v25.source import load_tables, compile_network
    from prefab_v25.data import COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC, PACK, CELL
    source = next(Path(p) for p in protected if p.endswith(".xlsb"))
    tables = load_tables(source)
    network, _ = compile_network(tables)
    arcs = {a.key: a for a in network.arcs}
    leads = [arcs[a].lead for a in (COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC)]
    recipe = arcs[PRODUCTION_ARC].recipes[PACK]
    assert leads == [20, 1, 1] and recipe == tuple(zip(CELL, (10, 6, 4)))
    orders = [o for g in network.groups for o in g.orders if any(item == PACK for item, _ in o.bom)]
    demand = sum(dict(o.bom)[PACK] for o in orders)
    profiles = rows(FROZEN / "formal_managerial_scenario_grid.csv")
    gamma = [Fraction(v) for p in profiles for v in json.loads(p["factor_paths"])[0]]
    positive = min(v for v in gamma if v > 0)
    assert len(profiles) == 55 and positive == Fraction(1, 4) and demand == 3003
    assert all(dict(o.bom)[PACK] == 1 for o in orders)
    assert not any("gurobipy" == m or m.startswith("gurobipy.") for m in sys.modules)
    baseline = dict(branch=subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
                    HEAD=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                    frozen_directory=str(FROZEN), frozen_entries_verified=verified,
                    upstream_manifests_verified=4, frozen_code_files_verified=5,
                    previous_four_packages_sha256="PASS", protected_input_files=len(protected),
                    workbook_sha256=digest(source), original_sheet_count=len(tables),
                    raw_bom_rows=len(tables["BOM"]), nodes=len(tables["nodes"]), arcs=len(network.arcs),
                    source_order_count=28000, bev_vins=len(orders), pack_equivalent_demand=demand,
                    bev_order_groups=len([g for g in network.groups if any(i == PACK for i, _ in g.representative.bom)]),
                    battery_bom=[10, 6, 4], battery_leads=leads,
                    risk_profiles=len(profiles), smallest_positive_L1_release=str(positive),
                    universal_catalog_component_usefulness_ceiling=demand * 4,
                    risk_semantics="L1 terminal component cumulative release; L2 production; L3 transport; unchanged",
                    post_periods="source61..74; relative1..14; reveal0",
                    cross_version_inputs_used=False, gurobi_imports=0, optimize_calls=0)
    assert baseline["HEAD"] == frozen["git_sha"]
    dump("baseline_identity.json", baseline)
    print(json.dumps(baseline, ensure_ascii=False))


if __name__ == "__main__":
    main()

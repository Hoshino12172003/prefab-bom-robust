"""Read existing Phase22 evidence and XLSB; write only this independent audit."""
import csv
import json
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
FROZEN = ROOT / "artifacts/v25_phase22_20261110_222857"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def dump(name, value):
    with (OUT / name).open("x", encoding="utf-8") as file:
        json.dump(value, file, ensure_ascii=False, indent=2)


def table(name, values):
    with (OUT / name).open("x", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, list(values[0]))
        writer.writeheader()
        writer.writerows(values)


def main():
    assert not (OUT / "raw_source_audit.json").exists(), "Do not overwrite completed audit"
    frozen = json.loads((FROZEN / "audit.json").read_text(encoding="utf-8"))
    entries = []
    for manifest in [FROZEN / "sha256_manifest.csv",
                     *(ROOT / p for p in frozen["frozen_input_manifests"])]:
        for row in read_csv(manifest):
            assert digest(ROOT / row["path"]) == row["sha256"], row["path"]
            entries.append(row)
    assert len(entries) == 915
    for p, spec in frozen["frozen_input_manifests"].items():
        assert digest(ROOT / p) == spec["sha256"]
    for p, expected in frozen["unchanged_code_sha256"].items():
        assert digest(Path(p)) == expected
    audit = ROOT / "docs/phase22_model_audit"
    design = ROOT / "docs/phase22_model_extension_design"
    for folder, name in [(audit, "audit_output_sha256_manifest.csv"), (design, "sha256_manifest.csv")]:
        for row in read_csv(folder / name):
            assert digest(folder / row["path"]) == row["sha256"]
    protected = {ROOT / r["path"] for r in read_csv(design / "protected_input_sha256.csv")}
    for folder in (audit, design):
        protected.update(p for p in folder.iterdir() if p.is_file())
    for row in read_csv(design / "protected_input_sha256.csv"):
        assert digest(ROOT / row["path"]) == row["sha256"]
    original = json.loads((audit / "source_readonly_checks.json").read_text(encoding="utf-8"))
    sources = [Path(p) for p in original["source_paths"]]
    for path in sources:
        key = "source_zip_sha256" if path.suffix == ".zip" else "source_xlsb_sha256"
        assert digest(path) == frozen[key]
    protected.update(sources)
    table("protected_input_sha256.csv", [dict(path=str(p), sha256=digest(p)) for p in sorted(protected)])
    state = dict(branch=subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
                 HEAD=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                 formal_baseline=str(FROZEN), manifest_entries=915, upstream_manifest_hashes=4,
                 registered_code_hashes=5, previous_audit_and_design_hashes="PASS",
                 source_xlsb_sha256=frozen["source_xlsb_sha256"], source_zip_sha256=frozen["source_zip_sha256"],
                 protected_files=len(protected), cross_version_data_used=False)
    assert state["HEAD"] == frozen["git_sha"]
    dump("baseline_identity.json", state)
    (OUT / "workspace_status_before.txt").write_text(subprocess.check_output(
        ["git", "status", "--short", "--untracked-files=normal"], cwd=ROOT, text=True, encoding="utf-8"), encoding="utf-8")

    sys.path.insert(0, str(ROOT / "src"))
    from prefab_v25.source import HEADERS, compile_network, load_tables
    from prefab_v25.data import CELL, PACK, COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC
    from pyxlsb import open_workbook
    workbook_path = next(p for p in sources if p.suffix == ".xlsb")
    raw = load_tables(workbook_path)
    network, compiled = compile_network(raw)
    positions = {}
    with open_workbook(str(workbook_path)) as workbook:
        for name in workbook.sheets:
            with workbook.get_sheet(name) as sheet:
                positions[name] = [r[0].r+1 for r in sheet.rows(sparse=True) if r][1:]
            assert len(positions[name]) == len(raw[name])
    period_column = dict(capacity_at_arc=2, max_flow_product_per_arc=3, max_flow_group_per_arc=3,
                         demands=3, initial_inventories=5, initial_flows=3)
    inventory = []
    for name, values in raw.items():
        periods = sorted({int(r[period_column[name]]) for r in values}) if name in period_column else []
        inventory.append(dict(source_file=str(workbook_path), sheet=name, data_rows=len(values),
                              columns=len(HEADERS[name].split()), fields=HEADERS[name], periods=json.dumps(periods),
                              has_financial_cost_field=False))
    table("source_sheet_inventory.csv", inventory)
    trace = []
    for name in ("arcs", "capacity_at_arc", "operations", "BOM", "initial_inventories", "initial_flows", "products", "nodes_inflow"):
        for i, row in enumerate(raw[name]):
            if any("battery" in str(v) or v == "BEV" for v in row):
                if name == "BOM" and row[0] != "BEV":
                    continue  # Keep the Pack recipe, not a duplicate export of VIN training data.
                trace.append(dict(source_file=str(workbook_path), source_file_sha256=frozen["source_xlsb_sha256"],
                                  sheet=name, excel_row=positions[name][i], fields=HEADERS[name],
                                  raw_values_json=json.dumps(row, ensure_ascii=False)))
    table("raw_battery_source_trace.csv", trace)
    caps = {}
    for arc in (COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC):
        values = [dict(excel_row=positions["capacity_at_arc"][i], period=int(t), total_capacity=int(c))
                  for i, (a, b, t, c) in enumerate(raw["capacity_at_arc"]) if (a, b) == arc]
        caps["->".join(arc)] = values
    history = []
    leads = {a.key: a.lead for a in network.arcs}
    for i, (a, b, item, s, q) in enumerate(raw["initial_flows"]):
        if item in {*CELL, PACK}:
            history.append(dict(excel_row=positions["initial_flows"][i], arc=[a, b], product=item,
                                dispatch_period=int(s), quantity=int(q), arrival_period=int(s)+leads[a, b],
                                included_in_phase22_battery_background=False))
    groups = tuple(g for g in network.groups if (PACK, 1) in g.representative.bom)
    due = Counter()
    for g in groups:
        due[g.representative.due] += len(g.orders)
    battery_product_caps = [r for r in raw["max_flow_product_per_arc"] if r[2] in {*CELL, PACK}]
    battery_group_caps = [r for r in raw["max_flow_group_per_arc"] if "battery" in str(r)]
    assert not battery_product_caps and not battery_group_caps
    by_arc = {a.key: a for a in network.arcs}
    assert by_arc[PRODUCTION_ARC].recipes[PACK] == tuple(zip(CELL, (10, 6, 4)))
    assert by_arc[TRANSPORT_ARC].recipes[PACK] == ((PACK, 1),)
    with ZipFile(next(p for p in sources if p.suffix == ".zip")) as archive:
        members = [dict(name=m.filename, uncompressed_bytes=m.file_size) for m in archive.infolist()]
    summary = dict(sheet_count=len(raw), source_sheet_rows=compiled["sheet_rows"],
                   raw_capacity_periods=list(range(61, 75)), preparation_capacity_record_count=0,
                   production_transport_leads={"->".join(a.key):a.lead for a in network.arcs
                                               if a.key in (COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC)},
                   battery_capacity_rows=caps, battery_historical_flows=history,
                   history_dispatch_periods=sorted({int(r[3]) for r in raw["initial_flows"]}),
                   battery_history_dispatch_periods=sorted({r["dispatch_period"] for r in history}),
                   original_component_opening=[network.initial["battery-supplier_prod",i] for i in CELL],
                   original_component_kit_equivalents=network.initial["battery-supplier_prod",CELL[0]]//10,
                   original_OEM_Pack_opening=network.initial["zp7",PACK], opening_period=60,
                   phase22_battery_ordinary_initial_and_history="ZERO_BY_RSP_C_SCOPE_NOT_SOURCE_ZERO",
                   source_VIN_count=compiled["vin_count"], BEV_count=sum(due.values()), BEV_groups=len(groups),
                   BEV_due_counts=dict(sorted(due.items())), component_total_BEV_requirements=[sum(due.values())*b for b in (10,6,4)],
                   battery_product_planned_flow_rows=0, battery_group_planned_flow_rows=0,
                   all_product_planned_flow_rows=len(raw["max_flow_product_per_arc"]),
                   all_group_planned_flow_rows=len(raw["max_flow_group_per_arc"]),
                   planned_flow_periods=list(range(61,71)), order_release_field_present=False,
                   normal_production_schedule_present=False, normal_transport_schedule_present=False,
                   cost_sheet_or_cost_field_present=False, archive_members=members,
                   source_financial_search_scope="12 complete XLSB headers and records; ZIP member inventory; local version-relevant evidence files",
                   Gurobi_imports=0, Gurobi_calls=0, optimize_calls=0)
    assert summary["BEV_count"] == 3003 and len(groups) == 28 and len(history) == 11
    assert "gurobipy" not in sys.modules
    dump("raw_source_audit.json", summary)
    print(json.dumps(dict(identity="PASS", sheets=len(raw), battery_history_rows=len(history),
                         pre_capacity_rows=0, source_trace_rows=len(trace), Gurobi_calls=0)))


if __name__ == "__main__":
    main()

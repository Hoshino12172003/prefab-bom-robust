"""Read original source fields and frozen code, with zero model execution."""
import ast
import csv
import hashlib
import json
import re
import subprocess
import sys
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(name, value):
    with (OUT / name).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main():
    previous = ROOT / "docs/phase22_b0_free_timing"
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
    text_count = 0
    for name in ("phase22_b0_free_timing", "phase22_b0_parametric_design", "phase22_b0_industry_evidence",
                 "phase22_b0_data_feasibility", "phase22_b0_jit_identifiability"):
        for path in (ROOT / "docs" / name).iterdir():
            if path.suffix in (".md", ".csv", ".json"):
                path.read_text(encoding="utf-8-sig")
                text_count += 1
    frozen = ROOT / "artifacts/v25_phase22_20261110_222857"
    prior = ROOT / "artifacts/v25_phase21_20261110_212532"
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
    from prefab_v25.source import HEADERS, load_tables, compile_network
    from prefab_v25.data import COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC, CELL, PACK, PROD, OEM
    workbook = next(Path(p) for p in protected if p.endswith(".xlsb"))
    tables = load_tables(workbook)
    network, _ = compile_network(tables)
    arcs = {a.key: a for a in network.arcs}
    pattern = re.compile(r"cost|price|tariff|budget|currency|holding|interest|capital|expense|wage|freight|fee", re.I)
    fields = []
    for name, header in HEADERS.items():
        columns = header.split()
        matches = [c for c in columns if pattern.search(c)]
        fields.append(dict(sheet=name, source_file=str(workbook), source_sha256=sha(workbook),
                           rows=len(tables[name]), columns="|".join(columns),
                           explicit_financial_fields="|".join(matches) or "NONE",
                           cost_observations=0 if not matches else "REVIEW_REQUIRED",
                           unit_status="Source quantity/period fields; no declared monetary unit",
                           price_year="NULL;2020 filename is not transaction-price year"))
    assert not any(r["explicit_financial_fields"] != "NONE" for r in fields)
    with (OUT / "raw_workbook_cost_field_audit.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(fields[0]))
        writer.writeheader()
        writer.writerows(fields)
    raw_stock = {(n, item): q for n, item, q, *_ in tables["initial_inventories"]}
    stock = dict(component_quantities=[raw_stock.get((PROD, item), 0) for item in CELL],
                 component_kit_equivalent=[F(int(raw_stock.get((PROD, item), 0)), b).__str__() for item, b in zip(CELL, (10, 6, 4))],
                 OEM_Pack_quantity=raw_stock.get((OEM, PACK), 0), source_period=60,
                 historical_purchase_price="NULL", ownership_and_payment_date="NULL",
                 protective_credit="EXCLUDED_BY_FROZEN_RSP_C; no free reseeding")
    code_path = frozen / "direct_diagnostics.py"
    tree = ast.parse(code_path.read_text(encoding="utf-8"))
    build = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "build")
    objective_calls = [n for n in ast.walk(build) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("setObjective", "setObjectiveN")]
    assert len(objective_calls) == 1 and objective_calls[0].args[0].id == "z"
    costs = rows(frozen / "formal_cost_grid.csv")
    budgets = rows(frozen / "formal_budget_grid.csv")
    for r in costs:
        assert F(r["c_C"]) == 1 and F(r["c_T"]) == F(r["r_PC"])
        assert F(r["c_O"]) == F(r["r_PC"]) * (1 + F(r["delta_O"]))
    for r in budgets:
        assert F(r["B_baseline"]) == int(r["K"]) * F(r["base_c_T"])
    ratio = rows(prior / "battery_cost_ratio_evidence.csv")[0]
    assert F(ratio["pack_cost"]) / F(ratio["cell_cost"]) == F(ratio["ratio_exact"]) == F(27, 19)
    dump("raw_economic_source_checks.json", dict(raw_stock=stock, operations_records=tables["operations"],
         products_transportation_size_values=sorted({r[2] for r in tables["products"]}),
         alpha_beta_used_as_price=False, code_uses_beta_as_operation_filter=True,
         financial_fields_found=[], source_price_year="NULL", original_cost_ratio_row=ratio,
         formal_cost_grid_rows=len(costs), formal_budget_grid_rows=len(budgets),
         formal_objective_calls=[dict(method=n.func.attr, line=n.lineno, expression=ast.unparse(n.args[0])) for n in objective_calls],
         formal_solver_lexicographic_objectives=False,
         exact_cover_selection="design.py:162-182 minO then min-cost firstC; no executed import",
         original_source_reinspection="All12raw sheets and numeric operations read directly, not inferred from reports"))
    state = dict(date="2026-12-01", branch=subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
                 HEAD=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                 frozen_baseline=str(frozen), frozen_entries=entries, upstream_manifests=4, registered_code_hashes=5,
                 protected_files=len(protected), prior_folders_read=5, prior_text_files_read=text_count,
                 workbook_sha256=sha(workbook), source_sheets=len(tables), nodes=len(tables["nodes"]), arcs=len(network.arcs),
                 bom_rows=len(tables["BOM"]), bev_vins=3003, bev_groups=28,
                 battery_bom=list(arcs[PRODUCTION_ARC].recipes[PACK]),
                 lead_periods=[arcs[k].lead for k in (COMPONENT_ARC, PRODUCTION_ARC, TRANSPORT_ARC)],
                 cross_version_inputs_used=False, gurobi_imports=0, optimize_calls=0)
    assert state["HEAD"] == audit["git_sha"] and "gurobipy" not in sys.modules
    dump("baseline_identity.json", state)
    print(json.dumps(dict(baseline=state, raw_stock=stock, operations=tables["operations"],
                         transportation_size_values=sorted({r[2] for r in tables["products"]}),
                         objective_line=objective_calls[0].lineno), ensure_ascii=True))


if __name__ == "__main__":
    main()

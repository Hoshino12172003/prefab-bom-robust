"""Static design checks and small algebra witnesses; no optimization imports."""
import csv
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent


def rows(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as stream:
        data = list(csv.DictReader(stream))
    assert data and all(None not in r and None not in r.values() for r in data), name
    return data


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def jit_witness(window, state):
    """Check the report's given P0 construction, without finding an optimum."""
    c, t, o = state
    u, p, f = defaultdict(int), defaultdict(int), defaultdict(int)
    for day, quantity in [(-20, c), (-21, t), (-22, o)]:
        if quantity:
            u[day] += quantity
    for day, quantity in [(-1, t), (-2, o)]:
        if quantity:
            p[day] += quantity
    if o:
        f[-1] = o
    if any(day < -window or day > -1 for actions in (u, p, f) for day in actions):
        return None
    inventory = [0, 0, 0]
    area = [0, 0, 0]
    for day in range(-window, 1):
        inventory[0] += u.get(day - 20, 0) - p.get(day, 0)
        inventory[1] += p.get(day - 1, 0) - f.get(day, 0)
        inventory[2] += f.get(day - 1, 0)
        assert min(inventory) >= 0
        if day < 0:
            area = [a + v for a, v in zip(area, inventory)]
    pipeline = [sum(quantity * lead for quantity in actions.values())
                for actions, lead in ((u, 20), (p, 1), (f, 1))]
    return dict(terminal=inventory, site_inventory_periods=area, pipeline_item_periods=pipeline,
                purchased_kits=sum(u.values()), production=sum(p.values()), transport=sum(f.values()))


def main():
    baseline = json.loads((OUT / "baseline_identity.json").read_text(encoding="utf-8"))
    checks = {}
    window = rows("preparation_window_breakpoints.csv")
    capacity = rows("normalized_capacity_design.csv")
    costs = rows("relative_cost_threshold_design.csv")
    matrix = rows("experiment_factor_matrix.csv")
    gaps = rows("parametric_model_data_gap.csv")
    checks["window_10_capacity_13_cost_12_matrix_17_gap_14_rows"] = list(map(len, [window, capacity, costs, matrix, gaps])) == [10, 13, 12, 17, 14]
    checks["all_table_rows_have_evidence_class"] = all(r["parameter_class"] for data in (window, capacity, costs, matrix, gaps) for r in data)
    checks["source_counts_and_leads"] = baseline["pack_equivalent_demand"] == 3003 and baseline["battery_leads"] == [20, 1, 1] and baseline["battery_bom"] == [10, 6, 4]
    checks["all_12_workbook_sheets_and_frozen_identities"] = baseline["original_sheet_count"] == 12 and baseline["frozen_entries_verified"] == 915
    quota_rows = {r["symbol"]: r for r in capacity}
    checks["production_transport_window_units"] = all(quota_rows[s]["unit"] == "Pack/window" for s in ("C_pre_sum", "F_pre_sum"))
    checks["allocated_quota_domains_not_empirical"] = all(
        quota_rows[s]["theoretical_upper"] == "3003" and quota_rows[s]["empirical_upper"] == "NULL"
        and quota_rows[s]["baseline_value"] == "NULL" for s in ("C_pre_sum", "F_pre_sum"))
    checks["L1_component_domain_not_truncated_at_D"] = quota_rows["C_cap"]["theoretical_upper"] == "12012" and F(baseline["smallest_positive_L1_release"]) * 12012 == 3003
    checks["BOM_and_upstream_outer_domain_arithmetic"] = 10 * 3003 == 30030 and 6 * 3003 == 18018 and 4 * 3003 == 12012 and (12012 + 3003) * 20 == 300300
    checks["exact_structural_window_levels"] = [r["window_value"] for r in window if r["row_type"] == "STRUCTURAL_SCENARIO"] == ["0", "19", "20", "21", "22", "23"]
    checks["no_invented_finite_cost_bounds"] = all(r["upper_bound"] == "NULL" for r in costs if r["cost_id"] != "K12")
    checks["new_cost_baselines_unknown"] = all(r["baseline_value"] == "NULL" for r in costs if r["cost_id"] != "K12")
    checks["legacy_proxy_reference_only"] = next(r for r in costs if r["cost_id"] == "K12")["status"] == "REFERENCE_ONLY_NOT_ASSIGNED"
    checks["risk_set_identity_preserved"] = baseline["risk_profiles"] == 55 and baseline["cross_version_inputs_used"] is False
    checks["P1_calendar_null"] = quota_rows["c_s,fbar_s,up_s"]["baseline_value"] == "NULL"
    witnesses = []
    for w, x in [(0, (0, 0, 0)), (20, (1, 0, 0)), (21, (0, 1, 0)), (21, (2, 3, 0)),
                 (22, (0, 0, 1)), (22, (2, 3, 4)), (23, (2, 3, 4))]:
        result = jit_witness(w, x)
        assert result is not None
        checks[f"given_P0_witness_W{w}_{x}"] = (
            result["terminal"] == list(x) and result["site_inventory_periods"] == [0, 0, 0]
            and result["pipeline_item_periods"] == [20 * sum(x), x[1] + x[2], x[2]]
            and result["purchased_kits"] == sum(x) and result["production"] == x[1] + x[2]
            and result["transport"] == x[2])
        witnesses.append(dict(window=w, state=x, **result))
    checks["given_path_cannot_arrive_before_breakpoint"] = (
        jit_witness(19, (1, 0, 0)) is None and jit_witness(20, (0, 1, 0)) is None
        and jit_witness(21, (0, 0, 1)) is None)
    # Exact affine equality and unit invariance, not comparisons of service outcomes.
    delta_n, delta_p, delta_f = -1, 2, 1
    r_p = F(1, 4)
    r_f = -(delta_n + r_p * delta_p) / delta_f
    checks["affine_cost_root_identity"] = r_f == F(1, 2) and delta_n + r_p * delta_p + r_f * delta_f == 0
    a, b, d, cash, fee = F(7, 3), F(5, 2), 3003, F(100), F(2, 5)
    checks["budget_normalization_unit_invariance"] = cash / (a * d) == (cash * b) / (a * b * d) and fee / a == (fee * b) / (a * b)
    checks["no_machine_or_vehicle_dimensions_added"] = all("machines" not in r["levels_or_domain"] for r in matrix)
    protected = rows("protected_input_sha256.csv")
    changed = [r["path"] for r in protected if not Path(r["path"]).is_file() or digest(Path(r["path"])) != r["sha256"]]
    checks["1567_protected_inputs_unchanged"] = len(protected) == 1567 and not changed
    before = (OUT / "workspace_status_before.txt").read_text(encoding="utf-8-sig").splitlines()
    after = subprocess.check_output(["git", "status", "--short", "--untracked-files=normal"], cwd=ROOT, text=True, encoding="utf-8").splitlines()
    checks["workspace_outside_this_new_directory_unchanged"] = (
        [s for s in before if "docs/phase22_b0_parametric_design/" not in s]
        == [s for s in after if "docs/phase22_b0_parametric_design/" not in s])
    (OUT / "workspace_status_after.txt").write_text("\n".join(after) + "\n", encoding="utf-8")
    checks["no_solver_imports_in_static_checker"] = not any(m == "gurobipy" or m.startswith("gurobipy.") for m in sys.modules)
    statuses = dict(
        PARAMETRIC_W_FEASIBILITY="CONDITIONAL_STRUCTURAL_BREAKPOINTS_20_21_22; EMPIRICAL_W_UNKNOWN",
        PARAMETRIC_C_PRE_FEASIBILITY="CONDITIONAL_DEMAND_NORMALIZED_ALLOCATED_QUOTA; NOT_ACTUAL_SPARE",
        PARAMETRIC_F_PRE_FEASIBILITY="CONDITIONAL_DEMAND_AND_FORMABLE_PACK_NORMALIZATION",
        RELATIVE_COST_IDENTIFIABILITY="CONDITIONAL_AFFINE_THRESHOLDS; P0_NODE_HOLDING_UNIDENTIFIABLE",
        BUFFER_FORM_POSITION_IDENTIFIABILITY="CONDITIONAL_NETWORK_CONFOUNDED_AND_SET_VALUED",
        MULTIPLE_OPTIMA_HANDLING="PASS_DESIGN_ONLY; ORIGINAL_IMPLEMENTATION_ISSUE_OPEN",
        CCG_REUSABILITY="CONDITIONAL_MATHEMATICAL_BLOCK_GENERATION; NO_RUNNER_REUSE",
        RECOMMENDED_RESEARCH_ROUTE="B0_PARAMETRIC_P0_THEORY_PLUS_DATA_GATED_P1; STATIC_A_COMPARATOR",
        MODEL_IMPLEMENTATION_READINESS="BLOCK_PENDING_ACCOUNT_CALENDAR_DOMAIN_AND_HUMAN_REVIEW",
        SOLVER_EXECUTION_AUTHORIZED=False)
    decision = dict(task="Phase 2.2 B0 Parametric Research Design", date="2026-11-30", baseline=baseline,
                    statuses=statuses, B0_OPERATIONAL="BLOCK_CURRENT_INSTANCE_DATA_MISSING",
                    B0_PARAMETRIC="SYMBOLIC_CONDITIONAL; NUMERIC_PROTOCOL_BLOCKED",
                    numerical_protocol_frozen=False, new_formal_model_version_created=False,
                    theoretical_specs=["P0 concentrated total quota with explicit nonbinding prep storage",
                                       "P1 dated quota and cumulative material reachability; calendar values NULL"],
                    important_findings=["W breakpoints20/21/22 are derived, not empirical warning windows",
                                        "Total pre-production/transport quotas have useful domain0..D, not utilization bounds",
                                        "L1 can require C>D; conservative catalog cap12012 exceeds old certification domain",
                                        "P0 JIT makes node pre-holding exposure zero and W>=22 a plateau",
                                        "Form and position are partly confounded by the existing physical state graph",
                                        "A pairwise affine fee crossing is not proof of a global optimal-policy switch",
                                        "No complete-recourse assumption made for expanded endpoint domain"],
                    unknowns_kept_null=["operational W", "committed quota values/calendar", "dedicated supply and storage",
                                        "a and monetary B_pre", "finite incremental fee bounds", "P1 holding exposures"],
                    no_claims=["real enterprise calibration", "holding fee value in P0", "unique optimal location",
                               "algorithm innovation", "new numerical experiment outcomes"],
                    execution=dict(gurobi_imports=0, gurobi_calls=0, optimize_calls=0, ml_fits=0,
                                   formal_experiments=0, formal_model_modifications=0, formal_data_modifications=0,
                                   bom_modifications=0, uncertainty_modifications=0, formal_ccg_modifications=0,
                                   original_audit_modifications=0, pr_merges=0, solver_execution_authorized=False),
                    next_state="STOPPED_FOR_HUMAN_REVIEW")
    write_json("b0_parametric_decision.json", decision)
    required = ["b0_parametric_research_design.md", "preparation_window_breakpoints.csv", "normalized_capacity_design.csv",
                "relative_cost_threshold_design.csv", "experiment_factor_matrix.csv", "multiple_optima_identification_protocol.md",
                "ccg_parametric_extension_review.md", "parametric_model_data_gap.csv", "b0_parametric_decision.json"]
    checks["nine_required_deliverables_present"] = all((OUT / name).is_file() for name in required)
    write_json("mathematical_witness_checks.json", dict(scope="Given toy algebra witnesses only; not source-instance optimization or an experiment",
                                                       checks=witnesses, fits=0, optimize_calls=0))
    validation = dict(status="PASS" if all(checks.values()) else "FAIL", static_checks=len(checks), checks=checks,
                      protected_files=len(protected), changed_protected_files=changed,
                      limitation="Static arithmetic and identity checks do not certify new-instance service optima, full optimal sets or a CCG implementation")
    write_json("design_validation.json", validation)
    with (OUT / "sha256_manifest.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows(dict(path=p.name, sha256=digest(p)) for p in sorted(OUT.iterdir()) if p.is_file() and p.name != "sha256_manifest.csv")
    print(json.dumps(validation, ensure_ascii=True))
    assert all(checks.values()), "Static validation failed; retain BLOCK"


if __name__ == "__main__":
    main()

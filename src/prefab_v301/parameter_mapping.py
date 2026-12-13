"""Machine-readable crosswalk from all frozen registry rows to input or audit fields."""
from __future__ import annotations

import csv
from pathlib import Path

from .adapter import REGISTRY_SHA256, ROOT, Candidate, digest, pointer, require


# Runtime fields are also used for locks and exact comparisons. Provenance fields
# settle the distinction between frozen evidence, selected values and writer output.
INTERNAL = {
    "period_duration": ("Instance.pre_days/post_days", "period; day"),
    "odc": ("Order.shipment / Activity.order_id", "order and finished state"),
    "weight": ("Order.quantity / Trace.on_time", "vehicle per order unit"),
    "v_domain": ("Activity inputs/outputs / replay start counts", "activity, state, time"),
    "early": ("Instance.start_days / replay PRE reveal receipt", "PRE date; boundary 0"),
    "risk_info": ("Instance.scenarios / joint_objectives", "one PRE; scenario-specific POST"),
    "exit_pipe": ("Instance.start_days / Instance.history", "completion at or before H-1"),
}
A_DIRECT = {
    "A.D.counts": "audit_case_a / Candidate.data.raw_counts",
    "A.D.activities": "Instance.activities",
    "A.D.orders": "Instance.orders / audit_case_a",
    "A.D.history": "Instance.history",
    "A.D.kit": "_case_a fees.kit / Activity.inputs",
    "A.D.path": "Candidate.data.formation_path_checks",
    "A.D.budget": "Instance.budget / Candidate.data.budget_ref",
    "A.D.stock_technical": "Instance.state_caps/node_caps",
    "A.S.extra": "_case_a verifies zero allocation / Instance.opening_lots",
    "A.S.cost_buy": "Activity.pre_cost for purchase",
    "A.S.cost_arc": "Activity.pre_cost for process and transport",
    "A.S.holding_value": "Instance.holding",
    "A.S.pre_caps": "Instance.pre_caps",
    "A.S.post_caps": "Instance.post_nominal_caps / Instance.scenarios",
    "A.S.event": "Candidate.data.risk_catalogs.events / audit_risk",
    "A.S.purchase": "Instance.activities / Instance.pre_caps / audit_case_a",
    "A.S.storage": "Instance.state_caps/node_caps",
    "A.S.divisor": "Instance.holding",
    "A.S.pipeline_charge": "_case_a checks zero pipeline charge",
    "A.S.setup_charge": "_case_a checks zero setup charge",
    "A.S.stock_volume": "_case_a checks one technical slot per item / replay",
    "A.K.PREP_TIME": "Instance.start_days / Instance.pre_days",
    "A.K.RISK_RATIO": "Instance.scenarios / audit_risk",
    "A.K.CAP_NOM": "audit_case_a original arc/date capacities",
    "A.K.BD_UNIT": "Trace.backlog_vehicle_days",
    "A.K.POST_PIPE": "Instance.history / replay POST receipts",
    "A.V3.sets": "Instance.nodes/states/activities/resource_units",
    "A.V3.ST": "Instance.states / Candidate.data.compiled_network.source_material_node_qualification",
    "A.V3.O": "Instance.orders",
    "A.V3.L": "Activity.lead",
    "A.V3.coef": "Activity.inputs/outputs/uses",
    "A.V3.base": "Instance.opening_lots",
    "A.V3.W": "Instance.pre_days",
    "A.V3.E": "_case_a verifies zero allocation / replay PRE",
    "A.V3.proc": "Instance.pre_caps",
    "A.V3.Cpost": "Instance.post_nominal_caps / Instance.scenarios",
    "A.V3.B": "Instance.budget",
    "A.V3.H": "Instance.post_days",
    "A.V3.risk": "Instance.scenarios / compile_scenarios",
    "A.V3.time_loss": "Candidate.data.risk_catalogs.events / audit_risk",
    "A.V3.CP": "Activity.pre_cost / Instance.holding",
    "A.V3.storage": "Instance.state_caps/node_caps",
    "A.V3.plan": "Instance.plan/plan_mode",
}
A_SETTINGS = {
    "W": "Instance.pre_days", "calendar_phase": "Instance.pre_caps / audit_case_a",
    "lead_supply": "Activity.lead for purchase", "release": "Instance.orders",
    "beta": "Instance.budget", "holding_annual": "Instance.holding",
    "acquisition_scale_other": "Activity.pre_cost for purchase / Instance.holding",
    "proc_scale": "Activity.pre_cost for process", "ship_scale": "Activity.pre_cost for transport",
    "risk_panel": "compile_scenarios", "g_evt": "compile_scenarios",
    "risk_duration_shift": "audit_risk / Instance.scenarios", "recovery_override": "audit_risk / Instance.scenarios",
    "plan_mode": "Instance.plan_mode", "eval_H": "Instance.post_days",
    "alpha_supply": "Instance.pre_caps for purchases / audit_case_a",
    "alpha_processing": "Instance.pre_caps for process / audit_case_a",
    "alpha_transport": "Instance.pre_caps for transport / audit_case_a",
}
B_SETTINGS = {
    "W": "Instance.pre_days", "pre_buy_total": "Instance.pre_totals",
    "pre_buy_daily": "Instance.pre_caps[BUY]", "pre_transport_ut": "Instance.pre_caps[UT]",
    "pre_process": "Instance.pre_caps[PROC]", "pre_transport_to": "Instance.pre_caps[TO]",
    "post_buy_daily": "Instance.post_nominal_caps[BUY]", "post_buy_total": "Instance.post_totals",
    "post_process": "Instance.post_nominal_caps[PROC]", "post_transport_ut": "Instance.post_nominal_caps[UT]",
    "post_transport_to": "Instance.post_nominal_caps[TO]", "post_assembly": "Instance.post_nominal_caps[ASSEMBLY]",
    "post_assembly_each": "Instance.post_nominal_caps[ASM_A,ASM_B]",
    "initial_H_each": "Instance.opening_lots[H_A,H_B]", "demand": "Order.quantity",
    "due": "Order.due", "release": "Order.release", "budget": "Instance.budget",
    "state_cap": "Instance.state_caps", "node_cap": "Instance.node_caps", "holding": "Instance.holding",
    "proc_scale": "Activity.pre_cost for process", "ship_scale": "Activity.pre_cost for transport",
    "risk_panel": "compile_scenarios", "g_evt": "compile_scenarios", "risk_duration": "audit_risk / Instance.scenarios",
    "recovery": "audit_risk / Instance.scenarios", "risk_availability": "audit_risk / Instance.scenarios",
    "eval_H": "Instance.post_days", "policy_comparison": "Instance.terminal", "terminal_O_allowed": "Instance.terminal",
}
B_DIRECT = {
    "B.D.break": "Candidate.data.compiled_network.activity_rows / Instance.start_days",
    "B.D.budget": "Candidate.data.baseline_feasibility / replay PRE",
    "B.S.risk": "Instance.scenarios / audit_risk",
    "B.S.stocks": "Instance.opening_lots",
    "B.S.limits": "_case_b accounting_and_boundaries / replay",
    "B.S.witness": "Candidate.data.restricted_analytic_witness",
    "B.S.legacy": "Candidate.data.legacy",
    "B.S.shared_factor": "Instance.terminal.fixed_shared",
    "B.K.REC_RHS": "Instance.scenarios / audit_risk",
    "B.K.PREP_TIME": "Instance.pre_days",
    "B.K.OTD": "Trace.on_time / Trace.backlog_vehicle_days",
    "B.V3.sets": "Instance.nodes/states/activities/resource_units",
    "B.V3.O": "Instance.orders",
    "B.V3.inventory": "Instance.opening_lots/history",
    "B.V3.coef": "Activity.inputs/outputs/lead/uses",
    "B.V3.caps": "Instance.pre_caps / Instance.post_nominal_caps / Instance.scenarios",
    "B.V3.risk": "Instance.scenarios",
    "B.V3.scope_cost": "Instance.budget/holding/pre_days/post_days / Activity.pre_cost",
}
EVIDENCE_ONLY = {"A.D.counts", "A.D.path", "A.K.CAP_NOM", "B.D.break", "B.D.budget"}
INACTIVE = {
    "A.N.MULTI": "one qualified BTO shipment state",
    "A.N.CREDIT": "no salvage credit",
    "A.N.HIST_WIP": "existing process-arc pipe represented once in Instance.history",
    "A.N.PI": "optional cost objectives disabled",
    "A.N.TREE": "perfect trajectory information",
    "B.N.PI": "optional cost objectives disabled",
    "B.N.TREE": "perfect trajectory information",
    "B.N.fixed_shared_count": "NULL valid only in baseline strategy-reoptimization mode",
    "B.V3.WIP": "no additional WIP or normal production plan in Case B",
}
INACTIVE_V3 = {
    "optional_stock_loss", "prob", "optional_cost", "trace", "size_compare", "baseline_proof_tolerance",
}


def _index(binding: str) -> str:
    if any(x in binding for x in ("scenario", "risk", "REC_RHS")):
        return "resource, POST relative day, effective scenario"
    if any(x in binding for x in ("pre_days", "pre_caps", "pre_totals", "start_days")):
        return "resource/activity, PRE relative day or window"
    if any(x in binding for x in ("post_days", "post_nominal", "post_totals", "plan")):
        return "resource/activity, POST relative day or horizon"
    if any(x in binding for x in ("holding", "pre_cost", "budget", "replay PRE")):
        return "PRE policy and activity or inventory state; holding per daily close"
    if any(x in binding for x in ("Order", "orders", "Trace")):
        return "order or scenario; POST relative day"
    if any(x in binding for x in ("opening_lots", "history", "receipt", "stocks")):
        return "lot and state; opening at 0 or historical arrival day"
    if any(x in binding for x in ("state_caps", "node_caps", "terminal", "storage")):
        return "node/material by event or reveal boundary"
    return "resource/activity/state index or source record"


def resolved_binding(c: Candidate, row: dict) -> tuple[str, str, str]:
    id = row["parameter_id"]
    key = id.split(".")[-1]
    if row["evidence_class"] == "UNKNOWN":
        return ("UNRESOLVED_NULL", "Candidate.parameter_registry (raw NULL); overlay "
                + c.data["unknown_to_override"][key], "original scope; no implicit time transform")
    if key == "OTD_BD_lock":
        return ("OUTPUT_AFTER_CERTIFICATION", "joint_objectives(on_time_floor, backlog_ceiling)", "all effective scenarios")
    if id in INACTIVE or (".V3." in id and key in INACTIVE_V3):
        return ("DISABLED_IN_SCOPE", INACTIVE[id] if id in INACTIVE else "disabled optional V3 interface: "+key,
                "inactive")
    if id.startswith("A.RAW."):
        _, _, sheet = id.split(".")
        return ("PROVENANCE_ONLY", f"Candidate.data.raw_source[{sheet}] / audit_case_a", "source row, original source day if applicable")
    if ".V3." in id and key in INTERNAL:
        target, axis = INTERNAL[key]
        return "MAPPED_RUNTIME", target, axis
    if id in {"B.S.witness", "B.S.legacy"}:
        return ("STATIC_WITNESS_ONLY" if id.endswith("witness") else "LEGACY_ONLY",
                B_DIRECT[id], "independent Case B variant")
    if id in EVIDENCE_ONLY:
        bind = A_DIRECT[id] if c.case == "A" else B_DIRECT[id]
        return "PROVENANCE_ONLY", bind, _index(bind)
    direct = A_DIRECT if c.case == "A" else B_DIRECT
    settings = A_SETTINGS if c.case == "A" else B_SETTINGS
    if id in direct:
        bind = direct[id]
    elif id == c.case + ".S." + key and key in settings:
        bind = settings[key]
    elif id.startswith("B.S.") and key in {a["id"] for a in c.data["compiled_network"]["activity_rows"]}:
        bind = f"Instance.activities[{key}]"
    else:
        raise ValueError(f"unmapped parameter {id}")
    return "MAPPED_RUNTIME", bind, _index(bind)


def build_mapping(candidates: tuple[Candidate, Candidate], root: Path = ROOT) -> list[dict]:
    path = root / "data" / "parameter_registry.csv"
    require(digest(path.read_bytes()) == REGISTRY_SHA256, "parameter registry SHA-256 mismatch")
    with path.open(encoding="utf-8-sig", newline="") as f:
        originals = list(csv.DictReader(f))
    lookup = {r["parameter_id"]: r for r in originals}
    require(len(lookup) == len(originals) == 184 and {c.case for c in candidates} == {"A", "B"},
            "registry or case coverage mismatch")
    seen = set()
    output = []
    for c in candidates:
        for r in c.parameter_registry:
            id = r["parameter_id"]
            require(id not in seen and id in lookup and r["case"] == c.case, f"registry cross-case or duplicate entry {id}")
            seen.add(id)
            old = lookup[id]
            for field in ("case", "symbol", "unit", "source_file", "source_hash", "source_field",
                          "evidence_class", "construction_route"):
                require(r[field] == old[field], f"{id}: CSV and candidate disagree on {field}")
            st, bind, index = resolved_binding(c, r)
            value = r["value"]
            if isinstance(value, dict) and "json_pointer" in value:
                require(pointer(c.data, value["json_pointer"]) is not None, f"{id}: NULL pointer")
            require(value is not None or st in {"UNRESOLVED_NULL", "DISABLED_IN_SCOPE", "OUTPUT_AFTER_CERTIFICATION"},
                    f"{id}: NULL is unexpectedly active")
            output.append({**old, "mapping_status": st, "code_binding": bind, "normalized_index": index})
    require(seen == lookup.keys(), "lookup lost parameters")
    return output


def write_mapping(path: Path, rows: list[dict]) -> None:
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

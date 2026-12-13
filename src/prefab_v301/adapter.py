"""Compile the two frozen V3.0.1 candidates into one solver-independent input."""
from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Mapping

from .formula import BD_CLOCK

State = tuple[str, str]  # node, item
Terms = tuple[tuple[State, int], ...]
ROOT = Path(__file__).resolve().parents[2]
HASHES = {
    "A": "eaaa96c2d50075bab048c02caec10bb2477a459c92cad8521f9d7d62b0b2fa23",
    "B": "eb12a502a7d97aed074e5f4fdb38d0242d9c74f066c3bff60a3db54792c37195",
}
REGISTRY_SHA256 = "d3237a97f5bd9b3c3c436da890ae35a21b072cffe9bd9d4c530a6d54c45c88a0"
OBJECTIVES = (
    "MAX_MIN_ON_TIME_VEHICLES",
    "MIN_MAX_BACKORDER_VEHICLE_DAYS",
    "MIN_PRE_INCREMENTAL_COST",
)
START_RESOURCE_RULE = "charge integer coefficient at start day across all same-day events; no reserve across stages"


class InputError(ValueError):
    """A candidate or an explicitly supplied plan violates its contract."""


def require(condition: bool, detail: str) -> None:
    if not condition:
        raise InputError(detail)


def count(value: object, name: str, minimum: int = 0) -> int:
    require(type(value) is int and value >= minimum, f"{name}: expected integer >= {minimum}")
    return value


def money(value: object) -> Fraction:
    require(type(value) in (int, float), "expected explicit numeric fee, rate or budget")
    try:
        result = Fraction(str(value))
    except ValueError as exc:
        raise InputError("nonfinite fee, rate or budget") from exc
    require(result >= 0, "negative fee, rate or budget")
    return result


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def fingerprint(value: object) -> str:
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode())


def pointer(data: object, path: str) -> object:
    """Resolve a registry JSON pointer without treating missing values as zero."""
    require(path.startswith("/"), f"invalid JSON pointer: {path}")
    for token in path.split("/")[1:]:
        token = token.replace("~1", "/").replace("~0", "~")
        try:
            data = data[int(token)] if isinstance(data, list) else data[token]
        except (KeyError, IndexError, ValueError, TypeError) as exc:
            raise InputError(f"unresolved JSON pointer: {path}") from exc
    return data


@dataclass(frozen=True)
class Candidate:
    case: str
    input_sha256: str
    data: Mapping

    @property
    def parameter_registry(self) -> list[dict]:
        return self.data["parameter_registry"]

    def experiment(self, experiment_id: str) -> dict:
        rows = [e for e in self.data["experiments"]
                if experiment_id == e["experiment_id"] or experiment_id in e["aliases"]]
        require(len(rows) == 1, f"{self.case}: unknown or ambiguous experiment {experiment_id}")
        return rows[0]


def load_candidate(case: str, root: Path = ROOT) -> Candidate:
    """Read a pinned candidate. The original workbook and PDF are provenance inputs."""
    require(case in HASHES, "case must be A or B")
    name = f"v301_case{case}_parameter_scenarios_v1.json"
    payload = (root / "experiments" / "configs" / name).read_bytes()
    require(digest(payload) == HASHES[case], f"{name}: unexpected SHA-256")
    data = json.loads(payload)
    require(data["case"] == case and data["schema_version"] == "v301-parameter-candidate/1.0",
            "candidate identity mismatch")
    require(data["execution_authorized"] is False, "unexpected execution authorization")
    return Candidate(case, HASHES[case], data)


def verify_sources(candidate: Candidate, root: Path = ROOT) -> tuple[str, ...]:
    """Verify original artifacts, including the external local PDF, and the frozen Git blob."""
    sources = candidate.data["sources_sha256"]
    for name, expected in sources.items():
        if "@" in name:
            path, commit = name.rsplit("@", 1)
            data = subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=root)
        else:
            data = (root / name).read_bytes()
        require(digest(data) == expected, f"source SHA-256 mismatch: {name}")
    return tuple(sources)


@dataclass(frozen=True)
class Activity:
    id: str
    kind: str
    lead: int
    inputs: Terms
    outputs: Terms
    uses: tuple[tuple[str, int], ...]
    pre_cost: Fraction | None
    order_id: str | None


@dataclass(frozen=True)
class Lot:
    id: str
    state: State
    quantity: int
    day: int
    source: str  # opening or history


@dataclass(frozen=True)
class Order:
    id: str
    quantity: int
    release: int
    due: int
    shipment: State
    assembly: str
    members: tuple[str, ...]
    qualification: str
    plan_attribute: str
    product_config: str
    required_inputs: Terms


@dataclass(frozen=True)
class FinishedState:
    product_config: str
    # None explicitly declares a shared physical pool of one product configuration.
    owner_order: str | None


@dataclass(frozen=True)
class PlanRow:
    source: str
    day: int
    quantity: int
    activities: tuple[str, ...]


@dataclass(frozen=True)
class Scenario:
    id: str
    rhs_sha256: str
    events: tuple[str, ...]
    post_caps: Mapping[str, tuple[int, ...]]


@dataclass(frozen=True)
class TerminalPolicy:
    id: str
    allowed: frozenset[State]
    shared: frozenset[State]
    modules: frozenset[State]
    min_shared: int
    min_modules: int
    fixed_shared: int | None
    fixed_total: int | None


@dataclass(frozen=True)
class Instance:
    case: str
    experiment_id: str
    input_sha256: str
    experiment_sha256: str
    evidence_admission: str
    sources_sha256: Mapping[str, str]
    settings: Mapping
    nodes: frozenset[str]
    states: frozenset[State]
    activities: Mapping[str, Activity]
    orders: Mapping[str, Order]
    finished_states: Mapping[State, FinishedState]
    opening_lots: tuple[Lot, ...]
    history: tuple[Lot, ...]
    pre_days: tuple[int, ...]
    post_days: tuple[int, ...]
    resource_units: Mapping[str, str]
    pre_caps: Mapping[str, tuple[int, ...]]
    post_nominal_caps: Mapping[str, tuple[int, ...]]
    scenarios: Mapping[str, Scenario]
    pre_totals: Mapping[str, int]
    post_totals: Mapping[str, int]
    plan_mode: str
    plan: tuple[PlanRow, ...]
    # Limits count all in-hand stock at a state, and one technical slot per item at its node.
    state_caps: Mapping[State, int]
    node_caps: Mapping[str, int]
    terminal: TerminalPolicy
    holding: Mapping[State, Fraction]
    budget: Fraction
    objectives: tuple[str, ...]

    def start_days(self, activity_id: str, phase: str) -> range:
        a = self.activities[activity_id]
        if phase == "PRE":
            if a.pre_cost is None:
                return range(0)
            return range(self.pre_days[0], min(0, 1 - a.lead))
        require(phase == "POST", "unknown activity phase")
        release = self.orders[a.order_id].release if a.order_id is not None else 0
        return range(release, len(self.post_days) - a.lead)


def terms(rows: list) -> Terms:
    return tuple(((node, sku), count(q, f"{node}/{sku} coefficient", 1)) for node, sku, q in rows)


def capacities(table: Mapping, ndays: int) -> dict[str, tuple[int, ...]]:
    result = {r: tuple(count(x, f"{r} capacity") for x in row) for r, row in table.items()}
    require(bool(result) and all(len(row) == ndays for row in result.values()), "resource horizon mismatch")
    return result


def compile_scenarios(candidate: Candidate, row: dict, H: int):
    data = candidate.data
    cat = data["risk_catalogs"][row["risk_catalog_id"]]
    nominal = capacities(cat["nominal_capacity_by_resource"], H)
    s = row["settings"]
    panel = cat["panels"][s["risk_panel"]][str(s["g_evt"])]
    require(row["effective_risk_scenarios"] == panel["effective_ids"], "effective risk selection differs from panel")
    ids = panel["effective_ids"]
    require(bool(ids) and len(set(ids)) == len(ids), "empty or duplicate effective risk set")
    rows = {x["scenario_id"]: x for x in cat["scenarios"]}
    scenarios = {}
    for id in ids:
        entry = rows[id]
        override = entry["effective_capacity_override"]
        require(set(override) <= set(nominal), "risk changes unknown resource")
        effective = {**nominal, **(capacities(override, H) if override else {})}
        require(fingerprint(effective) == entry["effective_sha256"] and entry["effective_id"] == id,
                f"{id}: effective risk identity mismatch")
        require(all(q <= n for r in nominal for q, n in zip(effective[r], nominal[r])),
                f"{id}: risk exceeds nominal capacity")
        scenarios[id] = Scenario(id, entry["effective_sha256"], tuple(entry["events"]), effective)
    return nominal, scenarios


def compile_instance(candidate: Candidate, experiment_id: str, policy: str) -> Instance:
    """Select one full candidate experiment and explicit terminal policy."""
    data = candidate.data
    row = candidate.experiment(experiment_id)
    s = row["settings"]
    pre_days = tuple(range(-count(s["W"], "W", 1), 0))
    H = count(s["eval_H"], "H", 1)
    require(tuple(row["pre_days"]) == pre_days, "PRE time axis mismatch")
    axes = data["decision_timing"]
    obj = data["objectives"]
    require(axes["pre_finish_cutoff_inclusive"] == 0 and axes["prep_pipeline_crossing_reveal"] is False
            and axes["independent_historical_pipeline"] is True
            and axes["reveal_contract"] == "scenario common PRE, full trajectory POST"
            and tuple(obj["sequential"]) == OBJECTIVES and obj["exact_prior_locks"] is True
            and obj["backorder"] == BD_CLOCK,
            "timing or objective contract mismatch")
    require(axes["resource_rule"] == START_RESOURCE_RULE, "unsupported resource timing contract")
    compile_case = _case_a if candidate.case == "A" else _case_b
    try:
        compiled = compile_case(data, row, policy)
        nominal, scenarios = compile_scenarios(candidate, row, H)
        inst = Instance(
            case=candidate.case, experiment_id=row["experiment_id"], input_sha256=candidate.input_sha256,
            experiment_sha256=fingerprint(row), evidence_admission=data["evidence_admission"],
            sources_sha256=dict(data["sources_sha256"]), settings=dict(s), pre_days=pre_days,
            post_days=tuple(range(H)), resource_units=dict(data["compiled_network"]["resources_by_unit"]),
            pre_caps=capacities(row["pre_capacity_by_resource"], len(pre_days)),
            post_nominal_caps=nominal, scenarios=scenarios, objectives=OBJECTIVES, **compiled,
        )
    except KeyError as exc:
        raise InputError(f"{candidate.case}/{experiment_id}: missing required field {exc}") from exc
    from .verification import validate_instance
    validate_instance(inst)
    return inst


def _keyed(rows):
    result = {}
    for row in rows:
        require(row.id not in result, f"duplicate ID {row.id}")
        result[row.id] = row
    return result


def _case_a(d: Mapping, row: Mapping, policy: str) -> dict:
    n, s = d["compiled_network"], row["settings"]
    raw = d["raw_source"]
    fees = d["incremental_costs"]
    inv = d["initial_state_storage_and_plan"]
    storage = inv["storage"]
    require(inv["extra_protection"] == 0 and inv["ordinary_materials_ineligible_for_prep"] is True
            and inv["pre_ordinary_schedule_load"] == 0, "unsupported PRE opening allocation")
    require(fees["prep_wip_and_transit_rate"] == fees["fixed_setup_charge"] == 0
            and fees["post_cost_in_prep_budget"] is False
            and fees["pre_existing_normal_stock_cost_in_prep"] is False, "unsupported PRE cost contract")
    require(storage["technical_volume_coefficient"] == 1 and storage["simultaneous_ordinary_and_protected"] is True,
            "unsupported storage contract")
    material = {x["id"]: x["group"] for x in n["original_non_vin_materials"]}
    native_states = {(x["node"], x["material"]) for x in n["source_material_node_qualification"] if x["material"] in material}
    activity = []
    caps = n["nonfinal_activity_defaults"]
    require(caps == {"resource_per_start": 1, "capacity_offset_days": 0, "integer": True},
            "unsupported original activity resource rule")
    for a in n["nonfinal_integer_activities"]:
        r = a["resource"]
        kind = n["arcs"][r]["kind"]
        scale = s[{"transport": "ship_scale", "processing": "proc_scale"}[kind]]
        activity.append(Activity(a["id"], kind, a["lead"], terms(a["negative_inputs"]),
                                 terms([a["positive_output"]]), ((r, 1),),
                                 money(fees["by_arc"][r]) * money(scale), None))
    for a in n["procurement_activities"]:
        sku = a["outputs"][0][1]
        require(a["capacity_offset_days"] == 0, "nonzero purchase resource offset")
        scale = 1 if sku in fees["kit"] else s["acquisition_scale_other"]
        activity.append(Activity(a["id"], "purchase", s[a["lead_from_setting"]], terms(a["inputs"]),
                                 terms(a["outputs"]), ((a["resource"], a["resource_per_start"]),),
                                 money(fees["procurement_by_item"][sku]) * money(scale), None))
    orders = []
    v = n["vehicle_assembly"]
    require(v["release_linked_assembly_and_delivery"] is True, "not a BTO assembly setting")
    for g in d["order_group_overlays"][s["release"]]:
        order_id = g["group_id"]
        require(g["destination"] == v["delivery_node"] and g["vehicle_weight"] == 1, "BTO destination or weight changed")
        finished = (g["destination"], order_id)
        aid = f"BTO:{order_id}"
        recipe = terms([[v["where"], sku, q] for sku, q in g["bom"].items()])
        config = fingerprint(sorted(recipe))
        activity.append(Activity(aid, "assembly", v["lead"], recipe,
                                 ((finished, 1),), ((v["resource"], v["capacity_per_order_unit"]),),
                                 None, order_id))
        orders.append(Order(order_id, g["demand"], g["release_day"], g["due_day"], finished,
                            aid, tuple(g["vin_ids"]), g["qualification"], g["plan_attribute"], config, recipe))
    nodes = frozenset(r[1] for r in raw["nodes"]["rows"])
    states = frozenset(native_states | {o.shipment for o in orders})
    caps_by_state = {(n, sku): q for n, sku, q, _ in storage["source_nonzero_item_max"]}
    opening = tuple(Lot(r["batch_id"], (r["node"], r["item"]), r["quantity"], 0, "opening")
                    for r in inv["normal_stock_lots"])
    hist = tuple(Lot(f"XLSB:initial_flows:{i}", (n["arcs"][r]["destination"], p), q, due, "history")
                 for i, r, p, _, _, _, due, q in d["historical_inbound"]["data"])
    activity_by_resource = {}
    for a in activity:
        if a.kind in {"processing", "transport"}:
            activity_by_resource.setdefault(a.uses[0][0], []).append(a)
    plan = []
    for table, matching in (("max_flow_product_per_arc", "product"), ("max_flow_group_per_arc", "group")):
        for i, orig, dst, product, source_day, q in raw[table]["rows"]:
            arcs = activity_by_resource[f"{orig}->{dst}"]
            matching_ids = tuple(a.id for a in arcs if (
                a.outputs[0][0][1] if matching == "product" else material[a.outputs[0][0][1]]
            ) == product)
            require(bool(matching_ids), f"{table}:{i}: no matched activity")
            plan.append(PlanRow(f"XLSB:{table}:{i}", source_day - d["calendar"]["source_anchor"], q, matching_ids))
    mask = d["comparison"]["terminal_mask_states"]
    require(policy in mask, f"unknown Case A terminal policy: {policy}")
    eligible = frozenset(tuple(x) for x in mask[policy])
    annual = money(s["holding_annual"]) / count(fees["hold_annual_days"], "annual days", 1)
    # All non-order inventories have explicit reference valuations. Finished vehicles are POST only.
    holding = {}
    for state in native_states:
        sku = state[1]
        other_acquisition = sku in fees["procurement_by_item"] and sku not in fees["kit"]
        scale = money(s["acquisition_scale_other"]) if other_acquisition else Fraction(1)
        holding[state] = annual * money(fees["holding_value_by_item"][sku]) * scale
    budget = money(s["beta"]) * Fraction(*d["budget_ref"]["budget_ref_exact"])
    require(budget == money(row["budget"]), "budget is inconsistent with fixed reference")
    return dict(nodes=nodes, states=states, activities=_keyed(activity), orders=_keyed(orders),
                finished_states={o.shipment: FinishedState(o.product_config, o.id) for o in orders},
                opening_lots=opening, history=hist, pre_totals={}, post_totals={}, plan_mode=s["plan_mode"],
                plan=tuple(plan), state_caps={x: caps_by_state.get(x, storage["max_units_other_state"]) for x in states},
                node_caps={x: storage["max_combined_technical_slots_per_node"] for x in nodes},
                holding=holding, budget=budget, terminal=TerminalPolicy(
                    policy, eligible, frozenset(), frozenset(), 0, 0, None, None))


def _case_b(d: Mapping, row: Mapping, policy: str) -> dict:
    n, s = d["compiled_network"], row["settings"]
    ini = d["initial_state"]
    boundary = d["accounting_and_boundaries"]
    require(not ini["history"] and ini["protective_ordinary_transfer"] == 0
            and ini["zero_new_protection_before_first_start"] is True, "unsupported B opening contract")
    require(boundary["pre_wip_fee"] == boundary["pre_transit_fee"] == boundary["terminal_return_or_scrap"] == 0
            and boundary["post_cost_excluded"] is True and boundary["physical_volume_technical_slots_per_item"] == 1,
            "unsupported B cost or storage contract")
    source_assembly = {a["id"]: a for a in n["activity_rows"] if a["phase"] == "POST_ONLY"}
    orders = _keyed(Order(o["order_id"], o["quantity"], o["release"], o["due"], tuple(o["shipment_state"]),
                          o["activity"], (o["order_id"],), "BTO_SINGLE", "NO_FIXED_PLAN",
                          o["shipment_state"][1], terms(source_assembly[o["activity"]]["inputs"]))
                    for o in row["orders"])
    order_by_activity = {o.assembly: o.id for o in orders.values()}
    activity = []
    for a in n["activity_rows"]:
        aid = a["id"]
        kind = {"BUY": "purchase", "MAKE": "processing", "SHIP": "transport", "ASSEMBLE": "assembly"}[aid.split("_")[0]]
        require(a["resource_offset_days"] == 0, "nonzero B resource offset")
        if a["phase"] == "PRE_POST":
            scale = {"processing": s["proc_scale"], "transport": s["ship_scale"], "purchase": 1}[kind]
            fee = money(a["prep_incremental_cost"]) * money(scale)
        else:
            require(a["phase"] == "POST_ONLY" and a["prep_incremental_cost"] is None and aid in order_by_activity,
                    "invalid B POST-only activity")
            fee = None
        activity.append(Activity(aid, kind, a["lead"], terms(a["inputs"]), terms(a["outputs"]),
                                 tuple(a["usage"].items()), fee, order_by_activity.get(aid)))
    nodes = frozenset(n["nodes"])
    states = frozenset(tuple(x) for x in n["legal_states"])
    ordinary = tuple(Lot(f"B:opening:{node}:{sku}", (node, sku), s["initial_H_each"] if sku in {"H_A", "H_B"} else q,
                         0, "opening") for node, sku, q in ini["quantity_by_state"])
    comp = d["comparison"]
    require(policy in comp["strategies"], f"unknown Case B terminal policy: {policy}")
    shared = frozenset(tuple(x) for x in comp["terminal_shared_states"])
    modules = frozenset(tuple(x) for x in comp["terminal_module_states"] if x[0] != "O" or s["terminal_O_allowed"])
    masks = {"P1": shared, "P2": modules, "P3": shared | modules, "OPEN": shared | modules, "ZERO": frozenset()}
    require(s["policy_comparison"] in {"STRATEGY_REOPT", comp["fixed_share_scope_id"]}, "unsupported policy comparison")
    is_fixed = s["policy_comparison"] == comp["fixed_share_scope_id"]
    require(not is_fixed or policy == "OPEN", "FIXED_SHARE is scoped to OPEN")
    require(not is_fixed or comp["fixed_shared_scope"] ==
            "use same budgets and resources; inside FIXED_SHARE impose ex-ante g+m=4 and g=fixed_shared_count on OPEN domain",
            "unknown fixed-share total contract")
    fixed_g = count(s["fixed_shared_count"], "fixed G") if is_fixed else None
    require(is_fixed or s["fixed_shared_count"] is None, "unexpected fixed share")
    return dict(nodes=nodes, states=states, activities=_keyed(activity), orders=orders,
                finished_states={o.shipment: FinishedState(o.product_config, o.id) for o in orders.values()},
                opening_lots=ordinary, history=(), pre_totals={"BUY": s["pre_buy_total"]},
                post_totals={"BUY": s["post_buy_total"]}, plan_mode="NONE", plan=(),
                state_caps={x: s["state_cap"] for x in states}, node_caps={x: s["node_cap"] for x in nodes},
                holding={x: money(s["holding"]) for x in states}, budget=money(s["budget"]),
                terminal=TerminalPolicy(policy, masks[policy], shared, modules, int(policy == "P3"),
                                        int(policy == "P3"), fixed_g, 4 if is_fixed else None))

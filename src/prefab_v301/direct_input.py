"""Typed Direct inputs. Only the small fixture adapter depends on the Phase 2 schema."""
import json
from dataclasses import dataclass
from fractions import Fraction

from .adapter import (ROOT, OBJECTIVES, Activity, FinishedState, Instance, Lot, Order,
                      Scenario, TerminalPolicy, capacities, count, digest, require, terms)
from .direct_preflight import START, RECEIPT, mathematical_body, semantic_hash
from .verification import validate_instance

P2 = ROOT / "experiments/configs/v301_direct_validation_manifest_phase2.json"
BASE = "6941ff8f5cb2864bb684fb1cf9b6eeb30aba6b98bf4e0d7c6f400973b4f9a98d"


def frozen():
    data = P2.read_bytes()
    require(digest(data) == BASE, "Phase 2 manifest changed")
    return json.loads(data)


def rational(n):
    return Fraction(*n["rational"]) if isinstance(n, dict) else Fraction(n)


@dataclass(frozen=True)
class Input:
    inst: Instance
    clock: str
    # Dedicated daily procurement resources. Other activity resources stay at start.
    procurement: frozenset[str]
    receipt_pre: dict[str, tuple[int, ...]]  # -W through 0-minus
    lifetime: dict[str, int]  # optional additional shared PRE + POST contract per trajectory

    def identity(self):
        i = self.inst
        validate_instance(i)
        require(i.pre_days and i.pre_days == tuple(range(-len(i.pre_days), 0))
                and i.post_days == tuple(range(len(i.post_days))) and i.scenarios
                and i.objectives == OBJECTIVES, "invalid timeline or objectives")
        require(self.clock in (START, RECEIPT), "clock")
        purchases = {r for a in i.activities.values() if a.kind == "purchase" for r, _ in a.uses}
        require(self.procurement <= purchases and all(self.procurement.intersection(dict(a.uses))
                for a in i.activities.values() if a.kind == "purchase"), "purchase mapping")
        require(not any(r in self.procurement for a in i.activities.values()
                        if a.kind != "purchase" for r, _ in a.uses), "ambiguous procurement resource")
        require(self.lifetime.keys() <= self.procurement, "contract resource")
        for n in self.lifetime.values():
            count(n, "contract")
        if self.clock == RECEIPT:
            require(self.receipt_pre.keys() == self.procurement.intersection(i.pre_caps),
                    "missing PRE receipt calendar including 0-minus")
            if self.receipt_pre:
                capacities(self.receipt_pre, len(i.pre_days) + 1)
        if i.pre_caps:
            capacities(i.pre_caps, len(i.pre_days))
        capacities(i.post_nominal_caps, len(i.post_days))
        for key, s in i.scenarios.items():
            require(s.id == key and key != "PRE" and s.post_caps.keys() == i.post_nominal_caps.keys(),
                    "scenario resources")
            capacities(s.post_caps, len(i.post_days))
            require(all(q <= n for r in s.post_caps for q, n in zip(s.post_caps[r], i.post_nominal_caps[r])),
                    "risk capacity above nominal")
        require(i.budget >= 0 and all(h >= 0 for h in i.holding.values()), "cost domain")
        require(all(a.id == name and a.kind in {"purchase", "transport", "processing", "assembly"}
                    for name, a in i.activities.items()), "activity binding")
        require(all(o.id == oid for oid, o in i.orders.items()), "order binding")
        body = mathematical_body(i)
        body["resource_clock"] = self.clock
        return semantic_hash([body, self.procurement, self.receipt_pre, self.lifetime,
                              i.input_sha256, i.experiment_sha256, i.experiment_id, i.terminal.id,
                              [(w, s.rhs_sha256, s.events, s.post_caps) for w,s in sorted(i.scenarios.items())],
                              i.opening_lots, i.history, sorted(i.orders.values(), key=lambda o:o.id)])


def fixture(row):
    f = row["full_input"]
    sha = semantic_hash(f)
    require(sha == row["math_sha256"] and f["clock"] == row["clock"], "fixture digest")
    clock = START if f["clock"] == "START_AND_RECEIPT_PROVEN_EQUIVALENT" else f["clock"]
    require(f["materialized_purchase_charge_offset"] == int(clock == RECEIPT)
            and f["contract_charge_offset"] == f["nonpurchase_charge_offset"] == 0
            and not f["historical_pipeline"] and not f["transfer_from_normal"]
            and f["pipeline_or_setup_fees"] == f["E"] == 0
            and f["volume_per_in_hand_item"] == 1, "unsupported fixture accounting")
    pre, post = tuple(f["pre_days"]), tuple(f["post_days"])
    require(f["pre_buy_receipt_days"] == [*pre, "0-"], "receipt dates")
    owner = {o["assembly"]: o["id"] for o in f["orders"]}
    activities = {}
    kinds = dict(BUY="purchase", SHIP="transport", MAKE="processing", ASSEMBLE="assembly")
    for a in f["activity_rows"]:
        k = a["id"]
        if a["phase"] == "POST_ONLY" and k not in owner:
            continue  # no corresponding BTO order
        fee = rational(a["prep_incremental_cost"]) if k in f["pre_activity_ids"] else None
        activities[k] = Activity(k, kinds[k.split("_")[0]], a["lead"], terms(a["inputs"]),
                                 terms(a["outputs"]), tuple(a["usage"].items()), fee, owner.get(k))
    orders = {o["id"]: Order(o["id"], o["demand"], o["release"], o["due"], tuple(o["delivery_state"]),
              o["assembly"], (o["id"],), "BTO_SINGLE", "NO_FIXED_PLAN", o["delivery_state"][1],
              activities[o["assembly"]].inputs) for o in f["orders"]}
    states = frozenset(map(tuple, f["legal_states"]))
    scenes = {k: Scenario(k, semantic_hash(v), (), capacities(v, len(post))) for k, v in f["post_caps"].items()}
    # Envelope for input validation only, never a new nominal scenario.
    envelope = {r: tuple(max(v) for v in zip(*(s.post_caps[r] for s in scenes.values())))
                for r in f["resources_by_unit"]}
    inst = Instance(
        case="B", experiment_id=row["fixture_id"], input_sha256=sha, experiment_sha256=sha,
        evidence_admission=f["variant"], sources_sha256={"phase2": BASE}, settings={},
        nodes=frozenset(f["nodes"]), states=states, activities=activities, orders=orders,
        finished_states={o.shipment: FinishedState(o.product_config, o.id) for o in orders.values()},
        opening_lots=tuple(Lot(str(j), (n, s), q, 0, "opening") for j, (n, s, q) in enumerate(f["normal_opening"])),
        history=(), pre_days=pre, post_days=post, resource_units=f["resources_by_unit"],
        pre_caps=capacities(f["pre_start_capacity"], len(pre)) if f["pre_start_capacity"] else {}, post_nominal_caps=envelope, scenarios=scenes,
        pre_totals={"BUY": f["pre_total_purchase"]} if f["pre_start_capacity"] else {},
        post_totals={"BUY": f["post_total_purchase"]}, plan_mode="NONE", plan=(),
        state_caps=dict.fromkeys(states, f["item_cap"]), node_caps=dict.fromkeys(f["nodes"], f["node_cap"]),
        terminal=TerminalPolicy("OPEN", frozenset(map(tuple, f["protection_terminal"])),
                                frozenset(), frozenset(), 0, 0, None, None),
        holding=dict.fromkeys(states, rational(f["holding_cost"])), budget=rational(f["pre_budget"]),
        objectives=tuple(f["objectives"]))
    receipt = {"BUY": tuple(f["pre_buy_receipt_capacity"])} if "BUY" in inst.pre_caps else {}
    require(inst.pre_caps or f["pre_total_purchase"] == 0, "PRE contract")
    return Input(inst, clock, frozenset({"BUY"}), receipt, {})

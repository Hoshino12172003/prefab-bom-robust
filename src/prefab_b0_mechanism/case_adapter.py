"""Additive wrapper over the frozen RSP-C loader and existing B0 specification.

No optimizer entry or synthetic-reference bypass. Raw ordinary battery credits
cannot be restored without changing the frozen Phase2.2 research instance.
"""
import csv
import hashlib
import json
from collections import Counter
from dataclasses import asdict, dataclass
from fractions import Fraction as F
from pathlib import Path

from prefab_v25.data import CELL, PACK, PROD, T1, OEM, NOMINAL, receipts
from prefab_v25.source import SOURCE_SHA256, load_tables, compile_network
from prefab_b0_parametric.phase22 import load_phase22
from prefab_b0_parametric.direct import build_direct
from prefab_b0_parametric.static_a import build_static_a
from prefab_b0_parametric.linear import Expr


def identity(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,
                                    separators=(",",":"),default=str).encode()).hexdigest()


def network_payload(net):
    """Canonical complete physical data, including every nonbattery branch."""
    pair_map = lambda data:[(list(k),v) for k,v in sorted(data.items())]
    return dict(periods=net.periods,source_sha256=net.source_sha256,
        arcs=[dict(origin=a.origin,destination=a.destination,lead=a.lead,capacity=a.capacity,
                   recipes=a.recipes) for a in net.arcs],
        groups=[dict(id=g.id,orders=[asdict(o) for o in g.orders]) for g in net.groups],
        initial=pair_map(net.initial),historical=net.historical,external=net.external,
        product_caps=pair_map(net.product_caps),group_caps=pair_map(net.group_caps),
        inventory_bounds=pair_map(net.inventory_bounds))


@dataclass(frozen=True)
class AutomotiveCase:
    network: object
    profiles: tuple
    catalog: tuple
    facts: dict


def load_automotive_case(root,workbook):
    root = Path(root)
    net,profiles = load_phase22(root,workbook)
    tables = load_tables(workbook)
    raw,audit = compile_network(tables)
    battery = {*CELL,PACK}
    assert net.source_sha256 == SOURCE_SHA256
    assert net.demand_weight == 3003 and len(net.groups) == 28
    assert net.periods == tuple(range(61,75))
    assert not any(q for (n,item),q in net.initial.items() if item in battery)
    assert not any(r[2] in battery for r in net.historical)
    assert not any(item in battery for n,item in net.external)
    assert net.historical == tuple(r for r in raw.historical if r[2] not in battery)
    assert net.external == tuple(r for r in raw.external if r[1] not in battery)
    assert net.inventory_bounds == raw.inventory_bounds
    assert net.product_caps == raw.product_caps and net.group_caps == raw.group_caps
    assert all(net.initial[k] == raw.initial.get(k,0) for k in net.initial if k[1] not in battery)
    for a,b in zip(net.arcs,raw.arcs):
        assert (a.key,a.lead,a.capacity) == (b.key,b.lead,b.capacity)
        if a.key != (OEM,"zp8"):
            assert a.recipes == b.recipes
        else:
            assert a.recipes == {g.id:g.representative.bom for g in net.groups}
    path = root / "artifacts/v25_phase22_20261110_222857/formal_managerial_scenario_grid.csv"
    with path.open(encoding="utf-8-sig",newline="") as stream:
        catalog = tuple(csv.DictReader(stream))
    assert len(catalog) == len(profiles) == 55
    factors = set()
    families = Counter()
    for row,p in zip(catalog,profiles):
        assert row["scenario_id"] == p.name
        raw_factors = tuple(tuple(F(v) for v in part) for part in json.loads(row["factor_paths"]))
        assert raw_factors == (p.release,p.production,p.transport)
        key = identity(raw_factors)
        assert key not in factors
        factors.add(key)
        affected = tuple(i+1 for i,values in enumerate(raw_factors) if any(v != 1 for v in values))
        family = "NR" if not affected else "L"+str(affected[0])
        assert len(affected) <= 1 and (row["layers"] or "NR") == family
        families[family] += 1
    due = Counter()
    for g in net.groups:
        assert all((o.node,o.due,o.bom,o.weight) == (g.representative.node,g.representative.due,g.representative.bom,g.representative.weight) for o in g.orders)
        due[g.representative.due] += len(g.orders)
    facts = dict(source_sha256=SOURCE_SHA256,network_sha256=identity(network_payload(net)),
        sheet_rows=audit["sheet_rows"],raw_VINs=audit["vin_count"],BEV_VINs=net.demand_weight,
        BEV_groups=len(net.groups),nodes=len(tables["nodes"]),arcs=len(net.arcs),
        arc_periods=sum(len(a.capacity) for a in net.arcs),
        compiled_recipes=sum(len(a.recipes) for a in net.arcs),
        recipe_inputs=sum(len(r) for a in net.arcs for r in a.recipes.values()),
        state_keys=len(net.state_keys()),external_keys=len(net.external),
        positive_nonbattery_initial_records=sum(q>0 for (n,item),q in net.initial.items() if item not in battery),
        nonbattery_initial_total=sum(q for (n,item),q in net.initial.items() if item not in battery),
        nonbattery_historical_rows=len(net.historical),
        nonbattery_historical_arrivals=sum(receipts(net,NOMINAL).values()),
        excluded_raw_battery_initial_quantity=sum(q for (n,item),q in raw.initial.items() if item in battery),
        excluded_raw_battery_historical_rows=sum(r[2] in battery for r in raw.historical),
        excluded_raw_battery_external_keys=sum(item in battery for n,item in raw.external),
        demand_by_source_period=dict(sorted(due.items())),risk_profiles=55,
        unique_factor_vectors=len(factors),risk_family_counts=dict(families),
        risk_catalog_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        ordinary_battery_credit_semantics="FROZEN_RSP_C_ZERO;NOT_RAW_ENTERPRISE_NORMAL_OPERATIONS",
        period_days=None,real_case_costs=None,real_case_spare_production=None,real_case_spare_transport=None)
    return AutomotiveCase(net,profiles,catalog,facts)


def risk_sets(case):
    result = {"NR":("NR",),"ALL55":tuple(p.name for p in case.profiles)}
    for family in ("L1","L2","L3"):
        result[family] = tuple(p.name for row,p in zip(case.catalog,case.profiles) if row["layers"] == family or p.name == "NR")
        assert len(result[family]) == 19
    return result


def build_case_specification(case,preparation,costs,mode,scenario_ids):
    """All choices explicit; ALL55 is a designed union, not an old pooled run."""
    names = tuple(scenario_ids)
    if not names or len(set(names)) != len(names):
        raise ValueError("explicit unique nonempty frozen risk subset required")
    profiles = {p.name:p for p in case.profiles}
    if set(names)-set(profiles):
        raise ValueError("risk outside frozen Phase2.2 catalog")
    chosen = tuple(profiles[n] for n in names)
    if mode == "A":
        comparator_mode = "P2" if costs.charges else "P1"
        return build_static_a(case.network,chosen,preparation,costs,comparator_mode)
    return build_direct(case.network,chosen,preparation,costs,mode)


def recourse_signature(direct):
    raw = direct.model.to_dict()
    return identity(dict(variables={k:v for k,v in raw["variables"].items() if k.startswith("post|")},
        rows=[r for r in raw["rows"] if r["name"].startswith("post|")]))


def fix_preparation(direct,assignment):
    """Future cross-risk evaluation freezes the entire preparation, not just x.

    Z is the service epigraph (tagged PRE by the original IR) and stays free.
    This only adds explicit equalities to a fresh solver-independent model.
    """
    names = {k for k,v in direct.model.variables.items() if v["stage"] == "PRE" and k != "Z"}
    if set(assignment) != names or any(type(q) is not int or q < 0 for q in assignment.values()):
        raise ValueError("complete integer first-stage witness required;Z excluded")
    for k in sorted(names):
        direct.model.row("fixed_preparation|"+k,Expr({k:F(1)}),"=",assignment[k])
    return direct

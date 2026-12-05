"""Hash-gated source adapter; never import archived runner/model modules."""
import csv
import hashlib
import json
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
from prefab_v25.data import CELL, PACK, OEM
from prefab_v25.source import load_tables, compile_network
from .schema import Profile


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_phase22(root, workbook):
    root = Path(root)
    frozen = root / "artifacts/v25_phase22_20261110_222857"
    audit = json.loads((frozen / "audit.json").read_text(encoding="utf-8"))
    for path,record in audit["frozen_input_manifests"].items():
        if digest(root / path) != record["sha256"]:
            raise ValueError("frozen manifest identity mismatch")
    for manifest in [frozen / "sha256_manifest.csv",*(root/p for p in audit["frozen_input_manifests"])]:
        with manifest.open(encoding="utf-8-sig",newline="") as stream:
            for row in csv.DictReader(stream):
                if digest(root / row["path"]) != row["sha256"]:
                    raise ValueError("frozen payload hash mismatch: "+row["path"])
    for path,expected in audit["unchanged_code_sha256"].items():
        if digest(path) != expected:
            raise ValueError("registered source code identity mismatch")
    source,_ = compile_network(load_tables(workbook))
    groups = tuple(g for g in source.groups if (PACK,1) in g.representative.bom)
    assembly = source.arcs[0]
    if assembly.key != (OEM,"zp8"):
        raise ValueError("source assembly identity mismatch")
    ids = {g.id for g in groups}
    arcs = (replace(assembly,recipes={k:v for k,v in assembly.recipes.items() if k in ids}),*source.arcs[1:])
    battery = {*CELL,PACK}
    net = replace(source,groups=groups,arcs=arcs,initial={},historical=tuple(r for r in source.historical if r[2] not in battery),
                  external=tuple(key for key in source.external if key[1] not in battery))
    net = replace(net,initial={key:source.initial[key] if key[1] not in battery else 0 for key in net.state_keys()})
    profiles = []
    with (frozen / "formal_managerial_scenario_grid.csv").open(encoding="utf-8-sig",newline="") as stream:
        for row in csv.DictReader(stream):
            factors = tuple(tuple(F(v) for v in values) for values in json.loads(row["factor_paths"]))
            profiles.append(Profile(row["scenario_id"],net.periods,*factors,identity="FROZEN_PHASE22:"+digest(frozen / "formal_managerial_scenario_grid.csv")))
    if net.demand_weight != 3003 or len(groups) != 28 or len(profiles) != 55:
        raise ValueError("formal instance shape mismatch")
    return net,tuple(profiles)

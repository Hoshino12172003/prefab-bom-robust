"""Reissue Phase 2 static references and a non-executable Direct candidate."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from .adapter import ROOT, digest, require
from .direct_preflight import normalized, semantic_hash
from .formula import BD_FORMULA_VERSION

DOCS = "docs/v301_phase2"
OLD_PATH = "experiments/configs/v301_direct_validation_manifest.json"
NEW_PATH = "experiments/configs/v301_direct_validation_manifest_phase2.json"
OLD_SHA = "e341b65916b0e3fadfb9f768a31bab20dc42fd7605f75f3b955c265f371edf03"
CERTIFICATE = "V301_PHASE2_RECOMPUTED_LEVELS.json"


def read_json(path: Path):
    return json.loads(path.read_bytes())


def exact(x):
    return Fraction(*x["rational"]) if isinstance(x, dict) else Fraction(x)


def lexicographic(policies, bd_column: str):
    """Recombine independent response sets with a common PRE and joint locks."""
    require(bool(policies), "independent certificate has no feasible policy")
    z = max(min(max(t["OTD"] for t in rows) for rows in responses.values())
            for _, responses in policies.values())
    first = {}
    for p, (cost, responses) in policies.items():
        eligible = [[t[bd_column] for t in rows if t["OTD"] >= z] for rows in responses.values()]
        if all(eligible):
            first[p] = (cost, max(min(values) for values in eligible))
    b = min(bound for _, bound in first.values())
    second = {p: cost for p, (cost, bound) in first.items() if bound == b}
    c = min(second.values())
    return {"z1": z, "z2": b, "z3": c, "level_1_policy_keys": sorted(first),
            "level_2_policy_keys": sorted(second),
            "level_3_policy_keys": sorted(p for p, cost in second.items() if cost == c)}


def recomputed_levels(g1, g2_rows, fixtures):
    references = {}
    for fixture in fixtures:
        fid = fixture["fixture_id"]
        scenes = set(fixture["full_input"]["post_caps"])
        if fid in g1:
            meta = g1[fid]
            require(meta["first_stage_vectors"] == 10 and meta["timed_PRE_count"] == 108, "G1 enumeration incomplete")
            policies = {
                ",".join(str(x) for x in e["terminal"]): (
                    Fraction(e["minimum_PRE_cost"]), e["attainable_deliveries_by_scenario"])
                for e in meta["policies"] if e["feasible"]
            }
            require(len(policies) == 10, "G1 terminal states missing or duplicated")
        else:
            rows = [r for r in g2_rows if r["fixture_id"] == fid and r["feasibility"].startswith("FEASIBLE")]
            by_prep = defaultdict(lambda: defaultdict(list))
            costs = {}
            for r in rows:
                pre = r["phase"] == "PRE"
                p = f"BUY_AT_{r['start']}" if pre and r["start"] else "NO_PRE"
                cost = Fraction(r["capacity_cost_PRE"])
                require(costs.setdefault(p, cost) == cost, "inconsistent PRE fee across scenarios")
                by_prep[p][r["scenario"]].append({k: int(r[k]) for k in ("OTD", "BD", "BD_original")})
            policies = {p: (costs[p], responses) for p, responses in by_prep.items()}
        require(all(set(responses) == scenes for _, responses in policies.values()), "partial scenario coverage")
        active = lexicographic(policies, "BD")
        paper = lexicographic(policies, "BD_original")
        prior = fixture["analytic_reference"]
        require(tuple(active[k] for k in ("z1", "z2", "z3")) == tuple(exact(prior[k]) for k in ("z1", "z2", "z3")),
                f"{fid}: Phase 2 differs numerically from the frozen candidate")
        references[fid] = {"adopted": active, "historical_pdf_counterfactual": paper,
                           "changed_levels_vs_pdf": [k for k in ("z1", "z2", "z3") if active[k] != paper[k]],
                           "terminal_optima_change_vs_pdf": active["level_3_policy_keys"] != paper["level_3_policy_keys"]}
    return references


def build(root: Path = ROOT):
    dir = root / DOCS
    sha = lambda path: digest((root / path).read_bytes())
    require(sha(OLD_PATH) == OLD_SHA, "historical Direct manifest identity changed")
    old = read_json(root / OLD_PATH)
    require(old["execution_authorized"] is False and len(old["calls"]) == 18
            and all(c["execution_authorized"] is False for c in old["calls"]), "historical authorization gate changed")
    for case in ("A", "B"):
        path = f"experiments/configs/v301_case{case}_parameter_scenarios_v1.json"
        require(sha(path) == old["source_identities"][f"case_{case.lower()}_config_sha256"]
                and read_json(root / path)["execution_authorized"] is False, f"frozen Case {case} identity changed")
    formula_path = f"{DOCS}/V301_PHASE2_FORMULA_CONVENTION.json"
    formula = read_json(root / formula_path)
    require(formula["formula_version"] == BD_FORMULA_VERSION
            and formula["balance_information_time"] == "END_OF_DAY_AFTER_DELIVERY"
            and formula["sum_start"] == "DUE_DAY_INCLUSIVE" and formula["sum_end"] == "H_MINUS_ONE_INCLUSIVE"
            and formula["observation_boundary"] == "H_AFTER_FINAL_DAILY_CLOSE"
            and formula["period_duration_days"] == 1, "incorrect Phase 2 formula semantics")
    evidence = [
        f"{DOCS}/PHASE2_G1_COMPLETE_ENUMERATION.csv", f"{DOCS}/PHASE2_G1_OPTIMALITY_CERTIFICATE.json",
        f"{DOCS}/PHASE2_G2_CLOCK_ENUMERATION.csv", f"{DOCS}/PHASE2_G2_INVENTORY_LEDGER.json",
        "docs/v301_independent_pre_solve_audit/enumerate_witnesses.py",
        "docs/v301_independent_pre_solve_audit/verify_witnesses.py",
    ]
    with (dir / "PHASE2_G2_CLOCK_ENUMERATION.csv").open(encoding="utf-8-sig", newline="") as stream:
        g2 = list(csv.DictReader(stream))
    require(len(g2) == 42 and len(read_json(dir / "PHASE2_G2_INVENTORY_LEDGER.json")) == 32,
            "G2 enumeration incomplete")
    fixture_inputs = {f["fixture_id"]: f["math_sha256"] for f in old["fixtures"]}
    for f in old["fixtures"]:
        require(semantic_hash(f["full_input"]) == f["math_sha256"], "historical fixture payload mismatch")
    refs = recomputed_levels(read_json(dir / "PHASE2_G1_OPTIMALITY_CERTIFICATE.json"), g2, old["fixtures"])
    require(sum(bool(r["changed_levels_vs_pdf"]) for r in refs.values()) == 4
            and all(r["changed_levels_vs_pdf"] in ([], ["z2"]) and not r["terminal_optima_change_vs_pdf"]
                    for r in refs.values()), "unexpected formula impact")
    cert = normalized({
        "schema": "v301-phase2-recomputed-levels/1", "formula_version": BD_FORMULA_VERSION,
        "formula_convention_sha256": sha(formula_path), "historical_manifest_sha256": OLD_SHA,
        "fixture_input_sha256": fixture_inputs, "independent_evidence_sha256": {p: sha(p) for p in evidence},
        "references": refs, "status": "STATIC_MATHEMATICAL_CERTIFICATE_ONLY",
    })
    cert_sha = digest(json_bytes(cert))
    implementation = {f"src/prefab_v301/{file}": sha(f"src/prefab_v301/{file}")
                      for file in ("adapter.py", "verification.py", "formula.py", "direct_preflight.py", "phase2_identity.py")}
    source = {**old["source_identities"], "formula_convention_sha256": sha(formula_path),
              "historical_formula_convention_sha256": old["source_identities"]["formula_convention_sha256"],
              "phase2_certificate_sha256": cert_sha,
              "phase2_static_implementation_sha256": semantic_hash(implementation)}
    new_fixtures = []
    for f in old["fixtures"]:
        fid = f["fixture_id"]
        adopted = cert["references"][fid]["adopted"]
        ref = {**f["analytic_reference"], **{k: adopted[k] for k in ("z1", "z2", "z3")},
               "recomputed_certificate_sha256": cert_sha, "formula_convention_sha256": sha(formula_path)}
        new_fixtures.append({**f, "historical_reference_sha256": f["reference_sha256"],
                             "analytic_reference": ref, "reference_sha256": semantic_hash(ref)})
    reference_by_id = {f["fixture_id"]: f["reference_sha256"] for f in new_fixtures}
    previous = {}
    calls = []
    for call in old["calls"]:
        fid, stage = call["fixture_id"], call["stage"]
        adopted = cert["references"][fid]["adopted"]
        prior = previous[(fid, stage-1)] if stage > 1 else None
        body = {
            "fixture_id": fid, "clock": call["clock"], "mathematical_input_sha256": fixture_inputs[fid],
            "phase2_reference_sha256": reference_by_id[fid], "profile_sha256": old["run_profile_sha256"],
            "stage": stage, "objective": call["objective"], "expected_stage_optimum": adopted[f"z{stage}"],
            "locks": {str(i): adopted[f"z{i}"] for i in range(1, stage)}, "source_identity": source,
            "predecessor_call_sha256": prior["call_sha256"] if prior else None,
        }
        new = {**body, "call_id": "P2-" + call["call_id"], "gate": call["gate"], "eligibility": call["eligibility"],
               "historical_call_id": call["call_id"], "historical_call_sha256": call["call_sha256"],
               "attainment_requires_prior_certificates": prior["call_id"] if prior else None,
               "call_sha256": semantic_hash(body), "execution_authorized": False}
        calls.append(new)
        previous[fid, stage] = new
    require(len({c["call_sha256"] for c in calls}) == 18
            and not ({c["call_sha256"] for c in calls} & {c["call_sha256"] for c in old["calls"]}),
            "call hash collision or stale identity")
    manifest = {
        **old, "schema": "v301-direct-validation-candidate/2", "state": "PHASE2_STATIC_REVIEW_ONLY_NOT_AUTHORIZED",
        "historical_manifest_path": OLD_PATH, "historical_manifest_sha256": OLD_SHA,
        "formula_version": BD_FORMULA_VERSION, "formula_convention_path": formula_path,
        "phase2_certificate_path": f"{DOCS}/{CERTIFICATE}", "phase2_implementation_files_sha256": implementation,
        "source_identities": source, "fixtures": new_fixtures, "calls": calls, "execution_authorized": False,
        "direct_backend_ready": False, "receipt_backend_ready": False,
        "observed": {"gurobi_initializations": 0, "optimize_calls": 0, "requested_tasks_executed": 0},
    }
    return cert, manifest


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path, help="Directory for two new static artifacts")
    out = ap.parse_args().output
    cert, manifest = build()
    out.mkdir(parents=True, exist_ok=True)
    files = ((out / CERTIFICATE, cert), (out / Path(NEW_PATH).name, manifest))
    require(all(not p.exists() for p, _ in files), "refusing to overwrite an existing artifact")
    for p, value in files:
        with p.open("xb") as f:
            f.write(json_bytes(value))
        print(digest(p.read_bytes()), p.name)


if __name__ == "__main__":
    main()

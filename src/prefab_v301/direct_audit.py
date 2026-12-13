"""Build-only audit. Exports are scratch files. No experimental execution."""
import csv
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import gurobipy as gp

from .adapter import ROOT, digest, require
from .direct_check import check, matrix, vector, witness
from .direct_input import BASE, fixture, frozen, rational
from .direct_milp import Direct
from .direct_preflight import semantic_hash, normalized
from .direct_stages import configure

CANDIDATE = ROOT / "experiments/configs/v301_direct_validation_manifest_phase3.json"
EVIDENCE = ROOT / "docs/v301_phase2"


def actions(rows):
    out = Counter()
    for t, a, q in rows:
        out[t, a] += q
    return dict(out)


def response(rows, dates):
    return actions(rows), {(t, o): 1 for o, t in dates.items() if t is not None}


def reference(d, row):
    ref = row["analytic_reference"]
    sparse, levels, _ = witness(d.data, actions(ref["attaining_pre_starts"]), {
        w: response(y["post_starts"], y["deliveries"]) for w, y in ref["attaining_scenario_ledger"].items()})
    require(levels == tuple(rational(ref[k]) for k in ("z1", "z2", "z3")), "reference mismatch")
    return vector(d, sparse), levels


def verify_archive(d, snap):
    """Replay historical alternatives against unlocked L1, including nonoptimal policies."""
    fid = d.data.inst.experiment_id
    g1 = json.loads((EVIDENCE/"PHASE2_G1_OPTIMALITY_CERTIFICATE.json").read_bytes())
    n = 0
    if fid in g1:
        for p in g1[fid]["policies"]:
            rec = {w: response(v["starts"], v["delivery_dates"]) for w, v in p["representative_recourse"].items()}
            for plan in p["all_PRE_schedules"]:
                x, levels, _ = witness(d.data, actions(plan["starts"]), rec)
                require(levels == (p["worst_OTD"], p["worst_BD_at_own_floor"], Fraction(plan["cost"])), "G1")
                check(d, snap, vector(d, x), levels)
                n += 1
    else:
        with (EVIDENCE/"PHASE2_G2_CLOCK_ENUMERATION.csv").open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if r["fixture_id"] != fid or not r["feasibility"].startswith("FEASIBLE"):
                    continue
                w = r["scenario"]
                rec = {s: ({}, {}) for s in d.data.inst.scenarios}
                rec[w] = response(json.loads(r["POST_starts"]), json.loads(r["deliveries"]))
                x, levels, traces = witness(d.data, actions(json.loads(r["PRE_starts"])), rec)
                require((traces[w].on_time, traces[w].backlog_vehicle_days, levels[2]) ==
                        (int(r["OTD"]), int(r["BD"]), Fraction(r["capacity_cost_PRE"])), "G2")
                check(d, snap, vector(d, x), levels)
                n += 1
    return n


def audit(env, folder):
    old = frozen()
    sources = {p.name: digest(p.read_bytes()) for p in sorted(Path(__file__).parent.glob("*.py"))}
    for path, sha in old["phase2_implementation_files_sha256"].items():
        require(digest((ROOT/path).read_bytes()) == sha, "Phase 2 code drift")
    evidence = {p.name: digest(p.read_bytes()) for p in sorted(EVIDENCE.glob("PHASE2_*"))}
    certificate = (ROOT/old["phase2_certificate_path"]).read_bytes()
    require(digest(certificate) == old["source_identities"]["phase2_certificate_sha256"]
            and digest((ROOT/old["formula_convention_path"]).read_bytes()) ==
            old["source_identities"]["formula_convention_sha256"], "certificate or formula drift")
    for name, sha in json.loads(certificate)["independent_evidence_sha256"].items():
        require(digest((ROOT/name).read_bytes()) == sha, "archive drift")
    contract = semantic_hash([BASE, sources, evidence, old["run_profile"]])
    calls, coverage = [], {}
    for row in old["fixtures"]:
        fid = row["fixture_id"]
        d = Direct(fixture(row), env)
        try:
            configure(d.model, old["run_profile"])
            values, levels = reference(d, row)
            predecessor = None
            for stage in range(1, 4):
                prior = old["calls"][len(calls)]
                require((fid, stage) == (prior["fixture_id"], prior["stage"]), "schedule")
                snap = matrix(d)
                ticks = check(d, snap, values, levels)
                require(levels[stage-1] == rational(prior["expected_stage_optimum"]), "reference mismatch")
                if stage == 1:
                    coverage[fid] = verify_archive(d, snap)
                export = Path(folder)/f"{fid}_{stage}.lp"
                require(not export.exists(), "existing export")
                d.model.write(str(export))
                require(export.stat().st_size > 0, "empty export")
                call = dict(call_id=f"P3-{fid}-L{stage}", gate=prior["gate"], fixture_id=fid,
                            clock=d.data.clock, stage=stage, objective=prior["objective"],
                            expected=prior["expected_stage_optimum"], scale=d.scale, objective_ticks=ticks,
                            identity=d.identity, phase2_call=prior["call_sha256"], contract=contract,
                            predecessor=predecessor, matrix_sha256=snap[3], execution_authorized=False,
                            variables=d.model.NumVars, constraints=d.model.NumConstrs, nnz=d.model.NumNZs,
                            repeated_rows=dict(Counter(k[0] for k in snap[2])))
                predecessor = call["call_sha256"] = semantic_hash(call)
                calls.append(call)
                # Static inspection only. Bind earlier witness levels, never the active objective.
                if stage < 3:
                    d._advance(levels[stage-1])
        finally:
            d.model.dispose()
    require(len(set(c["call_sha256"] for c in calls)) == len(calls) == 18, "call count")
    return normalized(dict(schema="V301-P3-matrix-review/1", execution_authorized=False,
        phase2_commit="221417f83834a9ba8f2289714d6e94f78df548c6", phase2_sha256=BASE,
        source_hashes=sources, independent_evidence=evidence, contract=contract, gates=old["gates"],
        profile=old["run_profile"], build_version=gp.gurobi.version(), calls=calls,
        unlocked_replays=coverage, solver_optimality="NOT_TESTED", planned_calls=18))


if __name__ == "__main__":
    with gp.Env(params={"OutputFlag": 0}) as env, TemporaryDirectory() as folder:
        result = audit(env, folder)
    print(json.dumps(result, indent=2, sort_keys=True))

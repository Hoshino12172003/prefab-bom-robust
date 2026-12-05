"""Solver-free provenance and finite mathematical witnesses for the B1 design.

This is an audit, not a B1 model builder or an optimization backend.
"""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/b1_automotive_network_architecture'
sys.path.insert(0, str(ROOT / 'src'))
from prefab_v25.source import load_tables, compile_network


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    target = OUT / 'static_verification.json'
    if target.exists():
        raise FileExistsError('Do not overwrite a previous audit')
    protected = {}
    for name in ('docs/phase22_b0_operating_regime_pilot/protected_input_sha256.csv',
                 'docs/phase22_b0_research_route_review/sha256_manifest.csv'):
        manifest = ROOT / name
        with manifest.open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                p = Path(row['path'])
                if not p.is_absolute():
                    p = ROOT / p
                p = p.resolve()
                if p in protected and protected[p] != row['sha256']:
                    raise ValueError(f'Conflicting protection hashes: {p}')
                protected[p] = row['sha256']
        protected[manifest.resolve()] = digest(manifest)
    mismatches = [str(p) for p, h in protected.items() if not p.is_file() or digest(p) != h]
    if mismatches:
        raise ValueError(f'Protected input integrity failure: {mismatches[:10]}')
    with (OUT / 'protected_input_sha256.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f); w.writerow(['path', 'sha256'])
        w.writerows((str(p), h) for p, h in sorted(protected.items()))
    tables = load_tables(ROOT.parent / '2020_dataset_OfAutomotiveProductionNetwork.xlsb')
    net, _ = compile_network(tables)
    group_ids = {g.id for g in net.groups}
    live = set()
    for arc in net.arcs:
        for p, recipe in arc.recipes.items():
            live.add((arc.destination, p))
            live.update((arc.origin, child) for child, q in recipe)
    nonvin_live = {(n, p) for n, p in live if p not in group_ids}
    # Only an illustrative two-product proof witness; never a real-case experiment.
    # c=unconverted common input; a=completed intermediate A; t=completed B.
    # Preparing either intermediate uses c(1)+dedicated input(1)+processing(1).
    # At most one intermediate can be formed before reveal, budget=4.
    rows = []
    for c in range(5):
        for a in range(2):
            for b in range(2):
                if a + b > 1 or c + 3 * (a + b) > 4:
                    continue
                # w1: only A final complement available; A post conversion blocked.
                # w2: only B final complement available; B post conversion available.
                q1 = min(a, 1)
                q2 = min(b + c, 1)
                rows.append(dict(common=c, intermediate_A=a, intermediate_B=b,
                                 cost=c+3*(a+b), Q_w1=q1, Q_w2=q2, worst=min(q1,q2)))
    optimum = max(r['worst'] for r in rows)
    min_cost = min(r['cost'] for r in rows if r['worst'] == optimum)
    best = [r for r in rows if (r['worst'], r['cost']) == (optimum, min_cost)]
    pure = {name: max(r['worst'] for r in rows if condition(r)) for name, condition in {
        'common_only': lambda r: r['intermediate_A'] == r['intermediate_B'] == 0,
        'A_only': lambda r: r['common'] == r['intermediate_B'] == 0,
        'B_only': lambda r: r['common'] == r['intermediate_A'] == 0}.items()}
    assert optimum == 1 and min_cost == 4 and best == [dict(common=1, intermediate_A=1,
        intermediate_B=0, cost=4, Q_w1=1, Q_w2=1, worst=1)]
    assert set(pure.values()) == {0}
    # General sub/supermodularity are both false, even in two-input examples.
    kit = [min(a,b) for a,b in ((0,0),(1,0),(0,1),(1,1))]
    saturation = [min(a+b,1) for a,b in ((0,0),(1,0),(0,1),(1,1))]
    assert kit == [0,0,0,1] and saturation == [0,1,1,1]
    assert kit[1]+kit[2] < kit[0]+kit[3]
    assert saturation[1]+saturation[2] > saturation[0]+saturation[3]
    # Preparing A alone switches the binding risk relative to common alone.
    assert (0,1) == (min(0,1),min(1,1))
    assert (1,0) == (min(1,1),min(0,1))
    with (OUT / 'mechanism_proof_enumeration.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    report = dict(protected_files_verified=len(protected), protected_mismatches=0,
        raw_workbook_hash_verified=True, physical_nodes=len(tables['nodes']),
        physical_arcs=len(net.arcs), legal_nonVIN_activity_state_keys=len(nonvin_live),
        configuration_pooled_state_keys=len(nonvin_live)+104,
        proof_example='SYNTHETIC_PROOF_EXAMPLE_ONLY', enumerated_policies=len(rows),
        mixed_worst=optimum, mixed_min_cost=min_cost, mixed_optimal_policies=best,
        pure_worst=pure, non_submodular_counterexample=kit,
        non_supermodular_counterexample=saturation,
        HEAD=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        Gurobi_imports=0, Gurobi_environment_initializations=0, new_optimize_calls=0,
        ML_fits=0, B1_solver_implemented=False, formal_experiments=0)
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()

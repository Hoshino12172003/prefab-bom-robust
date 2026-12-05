"""Exact static recourse comparison and anchor freeze, no solver imports."""
import csv
import json
import sys
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT / "src"))
from prefab_b0_mechanism.case_adapter import load_automotive_case,identity
from prefab_b0_mechanism.execution.legacy_recourse import compare_recourse,canonical_row
from prefab_b0_mechanism.execution.task_model import task_inputs
from prefab_b0_mechanism.execution.runner import source_code_identity
from prefab_b0_mechanism.execution.storage import digest,atomic_json
from prefab_b0_parametric.schema import Preparation,Costs
from prefab_b0_parametric.direct import build_direct


def csv_out(name,rows):
    with (OUT / name).open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def main():
    case=load_automotive_case(ROOT,ROOT.parent / "2020_dataset_OfAutomotiveProductionNetwork.xlsb")
    pre=Preparation(22,215,215,215,F(215),(2150,1290,860))
    costs=Costs(F(1,4),F(1,10));proofs=[];mapping=[]
    for p in case.profiles:
        proof,legacy,sources=compare_recourse(ROOT,case.network,(p,),pre,costs)
        # Normalize only the scenario alias; do NOT collapse service functions.
        canonical=[canonical_row(e,s).replace("post|"+p.name+"|","post|OMEGA|") for n,e,s in legacy.rows]
        proof["normalized_constraint_structure_sha256"]=identity(sorted(canonical))
        proofs.append(proof)
        if p.name == "NR":
            new=build_direct(case.network,(p,),pre,costs,"P1").model
            lookup=defaultdict(list)
            for name,expr,sense in new.rows:
                if name.startswith("post|"):
                    lookup[canonical_row(expr,sense)].append(name)
            for old,expr,sense in legacy.rows:
                expression=canonical_row(expr,sense)
                new_name=lookup[expression].pop(0)
                mapping.append(dict(original_constraint_id=old,original_code=sources[old],
                    original_variable_definition="same named integer post columns;domains hash="+proof["variable_domains_sha256"],
                    original_mathematical_expression=expression,new_constraint_id=new_name,
                    new_variable_mapping="s0_I/in/q/y/K_release → post|NR|I/in/q/y/K;sharedx_C,x_T,x_O,Z unchanged",
                    equivalence_basis="exact normalized affine-row multiset and per-column domains",
                    applicable_conditions="same frozen RSP-C network,profile and revealed terminalx;common preparation outside post",
                    difference="old procurement budget excluded from post comparison;B0 adds its own first-stage formation/costs"))
        print(json.dumps(dict(profile=p.name,rows=proof["rows"],coefficient_equivalence=True)),flush=True)
    assert len(proofs) == 55 and len(mapping) == 2920
    atomic_json(OUT / "original_recourse_equivalence_proof.json",dict(profiles=proofs,profile_count=55,
        checked_row_instances=sum(p["rows"] for p in proofs),checked_column_domain_instances=sum(p["variables"] for p in proofs),
        distinct_normalized_constraint_structures=len({p["normalized_constraint_structure_sha256"] for p in proofs}),
        all_coefficient_multisets_equal=True,all_variable_domains_equal=True,solver_crosscheck_pending=True,
        actual_Gurobi_imports=0,optimize_calls=0))
    csv_out("original_recourse_equivalence_mapping.csv",mapping)
    tasks=json.loads((ROOT / "docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json").read_text(encoding="utf-8"))
    def find(**conditions):
        found=[t for t in tasks if all(t.get(k) == v for k,v in conditions.items())]
        if len(found) != 1:
            raise ValueError((conditions,len(found)))
        return found[0]
    selected=[];uses={}
    def add(t,purpose):
        if t["task_id"] not in uses:
            selected.append(t);uses[t["task_id"]]=purpose
    for mode in ("A","P0","P1","P2"):
        add(find(kind="OPTIMIZATION",model=mode,scenario_ids=["NR"]),"case NR same-account representation/Full-budget anchor;P2 isZERO")
    no_buffer=next(t for t in tasks if t["kind"] == "OPTIMIZATION" and t["config"]["support"] == "No_buffer")
    add(no_buffer,"original No-buffer terminal support;all frozen55 risks retained")
    full=next(t for t in tasks if t["kind"] == "OPTIMIZATION" and t["model"] == "P1" and t["risk_set"] == "ALL55" and t["config"]["W"] == 22
              and t["config"]["C"] == t["config"]["F"] == 215 and t["config"]["support"] == "Full" and t["config"]["production_rate"] is None)
    static=next(t for t in tasks if t["kind"] == "OPTIMIZATION" and t["model"] == "A" and t["risk_set"] == "ALL55" and not t["config"]["pipeline_scale"] and t["config"]["h_node"] == "0")
    unreachable=next(t for t in tasks if t["kind"] == "OPTIMIZATION" and t["model"] == "P0" and t["risk_set"] == "ALL55" and t["config"]["W"] == 19)
    add(static,"same-account staticA comparison;no presumption about service gap")
    add(unreachable,"predeclared W19 reachability boundary,not selected from outcomes")
    add(full,"source Full optimum for fixed-policy cross-risk anchors;no new parameters")
    eval_nr=find(kind="FIXED_PREPARATION_EVALUATION",first_stage_source=full["task_id"]+"::secondary_cost_witness",scenario_ids=["NR"])
    eval_l1=find(kind="FIXED_PREPARATION_EVALUATION",first_stage_source=full["task_id"]+"::secondary_cost_witness",scenario_ids=["L1_S1_SHORT_ABRUPT"])
    add(eval_nr,"freeze full firststage;one nominal evaluation")
    add(eval_l1,"same preparation under one existing L1 trajectory;no representative reselection")
    aux=dict(eval_nr)
    aux.update(task_id="LEGACY_NR_FIXED_CROSSCHECK",kind="LEGACY_FIXED_RECOURSE_CROSSCHECK",model="LEGACY_FIXED_RECOURSE",
        experiments=["ORIGINAL_VS_NEW_FIXED_POLICY_RECOURSE"],comparison_task_id=eval_nr["task_id"],
        semantic_key=identity(dict(original_build="Phase22_original_construction_AST",source=full["task_id"],risk="NR")))
    selected.append(aux);uses[aux["task_id"]]="auxiliary validation ONLY:original post equations,same fixedx andNR;not a67th mechanism optimization"
    assert len(selected) == 11 and len({t["task_id"] for t in selected}) == 11
    positions={t["task_id"]:i for i,t in enumerate(selected)}
    for i,t in enumerate(selected):
        if t["kind"] != "OPTIMIZATION":
            assert positions[t["first_stage_source"].split("::")[0]] < i
    proto=json.loads((ROOT / "docs/phase22_b0_mechanism_pilot/pilot_protocol_identity.json").read_text(encoding="utf-8"))
    context_hashes={}
    for t in selected:
        *_,context=task_inputs(case,t)
        if t["kind"] == "LEGACY_FIXED_RECOURSE_CROSSCHECK":
            context["mode"]="LEGACY_FIXED_RECOURSE"
        context_hashes[t["task_id"]]=identity(context)
    frozen_paths=["docs/phase22_b0_mechanism_pilot/sha256_manifest.csv",
        "docs/phase22_b0_mechanism_pilot/pilot_task_manifest.csv",
        "docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json",
        "docs/phase22_b0_automotive_execution/protected_input_sha256.csv"]
    config=dict(schema="b0_automotive_anchor_execution_v0.1",default_execution_authorized=False,
        required_solver_version=[13,0,1],gurobi_parameters=proto["future_solver_parameters"],
        available_OS_RAM_start_gate_bytes=proto["future_available_OS_RAM_start_gate_bytes"],
        available_disk_start_gate_bytes=proto["future_available_disk_start_gate_bytes"],single_worker=True,
        allowed_output_relative_parent="experiments/b0_mechanism_anchor_runs",
        frozen_file_sha256={p:digest(ROOT / p) for p in frozen_paths},
        protected_input_register="docs/phase22_b0_automotive_execution/protected_input_sha256.csv",
        anchor_order=[t["task_id"] for t in selected],anchor_maximum_optimizer_calls=sum(t["maximum_optimizer_calls"] for t in selected),
        context_sha256_by_task=context_hashes,auxiliary_anchor_tasks={aux["task_id"]:aux},
        routine_policy="two lexicographic layers;frozenR0/R1 andN/P ranges;no routine joint box",
        joint_candidate_limit=128,unknown_optimize_interruption="STOP_FOR_REVIEW_NO_AUTOMATIC_REOPTIMIZATION",
        SDK_memory_scope="GUROBI_ENVIRONMENT_NOT_WHOLE_PYTHON_PROCESS",
        real_case_economic_calibration="BLOCK",real_case_operational_calibration="BLOCK")
    assert config["anchor_maximum_optimizer_calls"] == 111
    atomic_json(OUT / "automotive_execution_config.json",config)
    atomic_json(OUT / "frozen_anchor_tasks.json",selected)
    csv_out("anchor_task_manifest.csv",[dict(order=i+1,task_id=t["task_id"],kind=t["kind"],model=t["model"],risk_count=t["number_of_scenarios"],
        source_task_sha256=identity(t),frozen_source="AUXILIARY_VALIDATION_ONLY" if t is aux else "UNCHANGED_PILOT_TASK",purpose=uses[t["task_id"]],
        maximum_optimizer_calls=t["maximum_optimizer_calls"],first_stage_source=t["first_stage_source"],execution_authorized=False) for i,t in enumerate(selected)])
    atomic_json(OUT / "execution_authorization.json",dict(execution_authorized=False,scope="EXPLICIT_USER_AUTHORIZATION_REQUIRED_FOR_FROZEN_ANCHORS_ONLY",
        configuration_sha256=identity(config),source_code_sha256=source_code_identity(ROOT),
        network_identity=case.facts["network_sha256"],risk_catalog_sha256=case.facts["risk_catalog_sha256"],
        task_sha256={t["task_id"]:identity(t) for t in selected},formal_solver_execution_authorized=False))
    assert "gurobipy" not in sys.modules and "prefab_v25.model" not in sys.modules
    print(json.dumps(dict(anchor_tasks=len(selected),anchor_optimize_cap=config["anchor_maximum_optimizer_calls"],
        frozen_optimization_specs_unchanged=66,recourse_profiles_checked=55,rows_checked=sum(p["rows"] for p in proofs),execution_authorized=False)))


if __name__ == "__main__":
    main()

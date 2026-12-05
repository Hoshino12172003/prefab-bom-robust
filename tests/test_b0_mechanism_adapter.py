"""Automotive mapping, recourse identity and protocol guards; no SDK."""
import ast
import sys
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

import pytest
from prefab_b0_mechanism.case_adapter import (
    load_automotive_case,risk_sets,build_case_specification,recourse_signature,fix_preparation)
from prefab_b0_parametric.schema import Preparation,Costs
from prefab_b0_parametric.synthetic import exposure_costs
from prefab_b0_parametric.backend.mapping import bounded_policy_box,compile_model
from prefab_b0_parametric.backend.runtime import execute_authorized

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def case():
    return load_automotive_case(ROOT,ROOT.parent / "2020_dataset_OfAutomotiveProductionNetwork.xlsb")


@pytest.fixture(scope="module")
def models(case):
    pre = Preparation(22,215,215,215,F(215),(2150,1290,860),scope="PARAMETRIC_PHASE22_STRUCTURE_PILOT")
    return {m:build_case_specification(case,pre,exposure_costs(F(1,4),F(1,10)) if m == "P2" else Costs(F(1,4),F(1,10)),m,("NR",))
            for m in ("A","P0","P1","P2")}


def test_original_case_is_3003_not_715(case):
    assert case.facts["BEV_VINs"] == 3003 != 715
    assert case.facts["BEV_groups"] == 28
    assert sum(case.facts["demand_by_source_period"].values()) == 3003


def test_bom_and_leads_preserved(case):
    assert (case.facts["nodes"],case.facts["arcs"],case.facts["arc_periods"]) == (12,11,154)
    assert case.facts["sheet_rows"]["BOM"] == 87059
    assert case.facts["compiled_recipes"] == 119
    assert case.facts["recipe_inputs"] == 205


def test_nonbattery_normal_flows_preserved(case):
    assert case.facts["positive_nonbattery_initial_records"] == 78
    assert case.facts["nonbattery_initial_total"] == 22000
    assert case.facts["nonbattery_historical_rows"] == 106
    assert case.facts["nonbattery_historical_arrivals"] == 40000


def test_frozen_rsp_c_exclusions_are_explicit(case):
    assert case.facts["excluded_raw_battery_initial_quantity"] == 1912
    assert case.facts["excluded_raw_battery_historical_rows"] == 11
    assert case.facts["excluded_raw_battery_external_keys"] == 3
    assert case.facts["real_case_costs"] is None


def test_frozen_risks_are_55_not_manifest_file_count(case):
    assert case.facts["risk_profiles"] == case.facts["unique_factor_vectors"] == 55
    assert case.facts["risk_family_counts"] == dict(NR=1,L1=18,L2=18,L3=18)


def test_explicit_subsets_all_include_nominal(case):
    sets = risk_sets(case)
    assert [len(sets[k]) for k in ("NR","L1","L2","L3","ALL55")] == [1,19,19,19,55]
    assert all("NR" in v for v in sets.values())


@pytest.mark.parametrize("names",[(),("NR","NR"),("NEW_EVENT",)])
def test_outside_or_implicit_risks_rejected(case,names):
    p = Preparation(22,1,1,1,F(2),(10,6,4))
    with pytest.raises(ValueError):
        build_case_specification(case,p,Costs(F(1,4),F(1,10)),"P1",names)


def test_all_four_models_share_identical_post_specifications(models):
    assert len({recourse_signature(m) for m in models.values()}) == 1


def test_periods_are_original_labels_without_shifting_due_dates(case,models):
    assert case.network.periods == tuple(range(61,75))
    assert min(g.representative.due for g in case.network.groups) == 61
    assert models["P1"].model.metadata["original_post_labels"] == list(range(61,75))


def test_nonanticipativity_and_no_reference_to_synthetic_network(models):
    m = models["P1"].model
    assert m.metadata["source_sha256"] is not None
    assert not any(k.startswith("post|") for k,v in m.variables.items() if v["stage"] == "PRE")
    assert any(k.startswith("pre|p|") for k in m.variables)


@pytest.mark.parametrize("support",[(False,False,False),(True,False,False),(False,True,False),(False,False,True),(True,True,True)])
def test_ablation_restricts_terminal_support_not_required_intermediate_flows(case,support):
    p = Preparation(22,215,215,215,F(215),(2150,1290,860),allowed=support)
    direct = build_case_specification(case,p,Costs(F(1,4),F(1,10)),"P1",("NR",))
    assert direct.model.variables["pre|u|-22"]["ub"] > 0
    assert direct.model.variables["pre|p|-2"]["ub"] > 0
    assert direct.model.variables["pre|f|-1"]["ub"] > 0
    names = {r[0] for r in direct.model.rows}
    assert all(("pre_support_"+str(i) in names) == (not a) for i,a in enumerate(support))


def test_fixed_first_stage_includes_all_time_states_and_excludes_Z(models):
    from copy import deepcopy
    direct = deepcopy(models["P2"])
    fixed = {k:0 for k,v in direct.model.variables.items() if v["stage"] == "PRE" and k != "Z"}
    original_post = recourse_signature(direct)
    fix_preparation(direct,fixed)
    assert recourse_signature(direct) == original_post
    names = {r[0] for r in direct.model.rows}
    assert "fixed_preparation|x_C" in names and "fixed_preparation|H_U" in names
    assert "fixed_preparation|Z" not in names


def test_partial_first_stage_witness_refused(models):
    with pytest.raises(ValueError):
        fix_preparation(models["P1"],dict(x_C=0,x_T=0,x_O=0))


def test_synthetic_full_joint_policy_box_is_inapplicable_to_automotive(models):
    with pytest.raises(ValueError,match="too large"):
        bounded_policy_box(compile_model(models["P1"].model))


def test_no_execution_authorization_and_no_sdk(models):
    with pytest.raises(PermissionError):
        execute_authorized(models["P1"].model,{},dict(execution_authorized=False),"D:/must_not_create_b0_pilot")
    assert "gurobipy" not in sys.modules


def test_adapter_has_no_solver_import_or_optimization_call():
    tree = ast.parse((ROOT / "src/prefab_b0_mechanism/case_adapter.py").read_text(encoding="utf-8"))
    assert not any(isinstance(n,(ast.Import,ast.ImportFrom)) and "gurobi" in ast.unparse(n).lower() for n in ast.walk(tree))
    assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ("optimize","fit") for n in ast.walk(tree))


def test_pilot_tasks_have_no_routine_joint_enumeration():
    import json
    tasks = json.loads((ROOT / "docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json").read_text(encoding="utf-8"))
    assert len(tasks) == 289
    assert sum(t["maximum_optimizer_calls"] for t in tasks) == 1420
    assert sum(t["R1_aggregate_range_calls"] for t in tasks) == 264
    assert sum(t["joint_enumeration_calls"] for t in tasks) == 384
    assert sum(t["kind"] == "OPTIMIZATION" for t in tasks) == 66
    assert sum(t["kind"] == "FIXED_PREPARATION_EVALUATION" for t in tasks) == 220
    assert all(t["execution_authorized"] is False for t in tasks)


def test_cross_risk_witness_dependencies_precede_evaluation():
    import json
    tasks = json.loads((ROOT / "docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json").read_text(encoding="utf-8"))
    positions = {t["task_id"]:i for i,t in enumerate(tasks)}
    for i,t in enumerate(tasks):
        if t["kind"] != "OPTIMIZATION":
            assert positions[t["first_stage_source"].split("::")[0]] < i


def test_case_pilot_risk_membership_contains_only_frozen_vectors(case):
    import json
    tasks = json.loads((ROOT / "docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json").read_text(encoding="utf-8"))
    names = {p.name for p in case.profiles}
    for t in tasks:
        assert set(t["scenario_ids"]) <= names
        assert t["number_of_scenarios"] == len(t["scenario_ids"])


def test_predeclared_key_faces_refuse_subsampling_large_sets():
    import json
    tasks = json.loads((ROOT / "docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json").read_text(encoding="utf-8"))
    keys = [t for t in tasks if t["kind"] == "JOINT_CONFIGURATION_DIAGNOSTIC"]
    assert len(keys) == 3
    assert all(t["maximum_optimizer_calls"] == 128 for t in keys)
    assert all("NO_PARTIAL_SET_CLAIM" in t["on_candidate_count_exceeded"] for t in keys)

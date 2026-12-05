"""Independent B0 micro verification only; never import a solver."""
import ast
import sys
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
import pytest
from prefab_b0_parametric import Preparation, Costs, Plan, Policy, Profile, Charge, replay, cost_ledger, build_direct
from prefab_b0_parametric.preparation import aggregate_feasible, jit_plan, structural_bounds
from prefab_b0_parametric.synthetic import fixtures, GIVEN_PLANS, exposure_costs, profile
from prefab_b0_parametric.verification import (MicroRecourse, enumerate_plans, enumerate_reference,
                                              exact_micro_recourse, assignment_certificate)
from prefab_v25.data import CELL, PACK, PROD, OEM, T1


@pytest.mark.parametrize("fixture",fixtures(),ids=lambda f:f.id+"_"+f.purpose)
def test_predeclared_reference_and_direct_rows(fixture):
    f = fixture
    result = enumerate_reference(f.spec,f.costs,f.micro,f.profiles,f.mode)
    assert (result.value,result.cost,result.cost_optimal) == (f.expected_service,f.expected_cost,f.expected_policies)
    direct = build_direct(f.micro.network(),f.profiles,f.spec,f.costs,f.mode)
    # All projected feasible policies, not just one solver-selected optimum.
    for policy,record in result.references.items():
        values = assignment_certificate(direct,f.spec,record["plan"],f.micro,f.profiles,record["q"])
        assert direct.model.audit(values) == []
        assert direct.refs["cost"].value(values) == record["cost"]
        assert tuple(expr.value(values) for expr in direct.refs["x"]) == (policy.C,policy.T,policy.O)


@pytest.mark.parametrize("key",("V14","V16"))
def test_hand_supplied_timing_and_exposure(key):
    given = GIVEN_PLANS[key]
    f = fixtures()[4]
    prepared = replay(f.spec,given["plan"])
    assert prepared.policy == given["policy"]
    assert prepared.exposure == given["exposure"]
    assert prepared.states[-1]["V"] == (1 if key == "V14" else 0)
    assert prepared.states[0]["U"] == prepared.states[0]["WIP"] == prepared.states[0]["V"] == 0


def test_nonzero_exposure_is_not_forced_when_jit_is_available():
    f = fixtures()[4]
    early = replay(f.spec,GIVEN_PLANS["V16"]["plan"])
    late = replay(f.spec,jit_plan(Policy(0,1,0)))
    c = exposure_costs(T=F(1,2))
    assert cost_ledger(c,"P2",early)["total"] == F(3,2)
    assert cost_ledger(c,"P2",late)["total"] == 1
    assert late.exposure["T"] == 0


@pytest.mark.parametrize("window,expected",[(19,{Policy(0,0,0)}),
    (20,{Policy(0,0,0),Policy(1,0,0)}),
    (21,{Policy(0,0,0),Policy(1,0,0),Policy(0,1,0)}),
    (22,{Policy(0,0,0),Policy(1,0,0),Policy(0,1,0),Policy(0,0,1)}),
    (23,{Policy(0,0,0),Policy(1,0,0),Policy(0,1,0),Policy(0,0,1)})])
def test_p0_p1_projection_and_cost_optimum_equivalence(window,expected):
    f = fixtures()[4]
    spec = replace(f.spec,window=window)
    p0 = enumerate_reference(spec,f.costs,f.micro,f.profiles,"P0")
    p1 = enumerate_reference(spec,f.costs,f.micro,f.profiles,"P1")
    assert set(p0.references) == set(p1.references) == expected
    assert (p0.value,p0.cost,p0.service_optimal,p0.cost_optimal) == (p1.value,p1.cost,p1.service_optimal,p1.cost_optimal)
    direct = build_direct(f.micro.network(),f.profiles,spec,f.costs,"P0")
    for record in p0.references.values():
        assert direct.model.audit(assignment_certificate(direct,spec,record["plan"],f.micro,f.profiles,record["q"])) == []


def test_node_only_p2_matches_p1_under_Q():
    f = fixtures()[4]
    base = Costs(F(1),F(1))
    p1 = enumerate_reference(f.spec,base,f.micro,f.profiles,"P1")
    p2 = enumerate_reference(f.spec,exposure_costs(1,1,C=1,T=2,O=3),f.micro,f.profiles,"P2")
    assert (p1.value,p1.cost,p1.cost_optimal) == (p2.value,p2.cost,p2.cost_optimal)


def test_p2_pipeline_expense_effect_not_called_temporal_infeasibility():
    f = next(f for f in fixtures() if f.id == "V17")
    p1 = enumerate_reference(replace(f.spec,budget=F(3)),Costs(F(1),F(1)),f.micro,f.profiles,"P1")
    p2 = enumerate_reference(replace(f.spec,budget=F(3)),f.costs,f.micro,f.profiles,"P2")
    assert p1.value == 1 and p2.value == 0
    assert aggregate_feasible(f.spec,Policy(0,0,1))  # Still physically possible.


def test_QR_invalidates_P0_projection_claim():
    f = next(f for f in fixtures() if f.id == "V20")
    with pytest.raises(ValueError,match="P0"):
        aggregate_feasible(f.spec,Policy(0,2,0))
    with pytest.raises(ValueError,match="P0"):
        build_direct(f.micro.network(),f.profiles,f.spec,f.costs,"P0")


def test_l1_cumulative_floor_release_including_c4_boundary():
    micro = MicroRecourse()
    slow = profile("L1",layer=0)
    assert exact_micro_recourse(micro,slow,Policy(3,0,0))[0] == 0
    assert exact_micro_recourse(micro,slow,Policy(4,0,0))[0] == 1
    f = fixtures()[1]
    spec = replace(f.spec,supply=4,components=(40,24,16),budget=F(4))
    plan = jit_plan(Policy(4,0,0))
    direct = build_direct(micro.network(),(slow,),spec,f.costs,"P1")
    assignment = assignment_certificate(direct,spec,plan,micro,(slow,),1)
    assert direct.model.audit(assignment) == []
    # Forging full release without scenario permission is detected by floor rows.
    assignment[next(iter(direct.refs["post"]["L1"]["release"][1].terms))] = 4
    assert any("floor_" in name for name in direct.model.audit(assignment))


def test_changing_release_over_time_does_not_create_arrival_risk_alias():
    micro = MicroRecourse(production_caps=(1,1,1,1),transport_caps=(1,1,1,1),dues=(4,))
    delayed = Profile("DELAY",micro.periods,(F(1,4),F(1),F(1),F(1)),(F(1),)*4,(F(1),)*4)
    assert exact_micro_recourse(micro,delayed,Policy(1,0,0))[0] == 1


@pytest.mark.parametrize("plan",[
    Plan(((-19,1),)),
    Plan(((-20,1),),((-1,1),)),
    Plan(((-21,1),),((-1,1),),((-1,1),)),
    Plan(((-22,1),),((-2,1),),((0,1),)),
])
def test_incomplete_or_premature_operations_rejected(plan):
    with pytest.raises(ValueError):
        replay(fixtures()[4].spec,plan)


def test_duplicate_event_rejected():
    with pytest.raises(ValueError,match="duplicate"):
        replay(fixtures()[4].spec,Plan(((-20,1),(-20,0))))


def test_symbolic_costs_preserved_until_numeric_instantiation():
    costs = Costs()
    assert costs.alpha is costs.beta is None
    with pytest.raises(ValueError,match="explicit"):
        costs.numeric("P1")


def test_exact_string_parameters_are_canonical_and_zero_window_valid():
    f = fixtures()[4]
    spec = replace(f.spec,window=0,budget="3/2")
    assert spec.budget == F(3,2)
    costs = Costs("1/3","2/3")
    assert costs.alpha == F(1,3) and costs.beta == F(2,3)
    result = enumerate_reference(spec,costs,f.micro,f.profiles)
    assert result.value == 0 and result.cost == 0 and result.cost_optimal == (Policy(0,0,0),)


def test_p2_missing_or_duplicate_rates_rejected():
    with pytest.raises(ValueError,match="six"):
        Costs(F(0),F(0)).numeric("P2")
    full = exposure_costs()
    with pytest.raises(ValueError,match="six"):
        replace(full,charges=(*full.charges,full.charges[0])).numeric("P2")
    with pytest.raises(ValueError,match="silently"):
        full.numeric("P1")


def test_no_actual_payment_wacc_or_currency_relabeling():
    with pytest.raises(ValueError):
        Charge("T",F(1),"NODE_HOLDING","ACTUAL_ENTERPRISE_FEE")
    with pytest.raises(ValueError):
        replace(Costs(F(0),F(0)),unit="USD").numeric("P1")


def test_total_cost_bridge_has_one_acquisition_only():
    f = fixtures()[4]
    c = Costs(F(2,3),F(1,7))
    for policy in (Policy(1,0,0),Policy(0,1,0),Policy(0,0,1)):
        prepared = replay(f.spec,jit_plan(policy))
        ledger = cost_ledger(c,"P1",prepared)
        assert ledger["acquisition"] == 1
        assert ledger["total"] == sum(x*k for x,k in zip((policy.C,policy.T,policy.O),c.terminal_reference))


def test_ties_return_complete_policy_projection_and_ranges():
    f = next(f for f in fixtures() if f.id == "V15")
    result = enumerate_reference(f.spec,f.costs,f.micro,f.profiles)
    assert len(result.cost_optimal) == 2
    assert result.coordinate_ranges() == {"C":(0,0),"T":(0,1),"O":(0,1)}
    assert set(result.service_optimal) == set(result.cost_optimal)


def test_budget_secondary_is_strictly_separate_objective():
    f = fixtures()[4]
    model = build_direct(f.micro.network(),f.profiles,f.spec,f.costs).model
    assert [sense for sense,expr in model.objectives] == ["max","min"]
    assert model.objectives[0][1].terms == {"Z":F(1)}
    assert "Z" not in model.objectives[1][1].terms


def test_nonanticipativity_is_one_shared_pre_block():
    f = fixtures()[4]
    model = build_direct(f.micro.network(),f.profiles,f.spec,f.costs).model
    pre = [n for n,s in model.variables.items() if s["stage"] == "PRE"]
    assert not any("L1" in n or "L2" in n or "L3" in n or "NR" in n for n in pre)
    assert {s["stage"] for s in model.variables.values() if s["stage"].startswith("POST:")} == {"POST:"+p.name for p in f.profiles}


def test_regular_initial_battery_credit_rejected():
    f = fixtures()[4]
    net = f.micro.network()
    for changed in (replace(net,initial={(OEM,PACK):1}),
                    replace(net,historical=((T1,OEM,PACK,0,1),)),
                    replace(net,external=((PROD,CELL[0]),))):
        with pytest.raises(ValueError,match="RSP-C"):
            build_direct(changed,f.profiles,f.spec,f.costs)


def test_full_network_BOM_not_replaced_by_battery_chain_heuristic():
    f = fixtures()[4]
    net = f.micro.network()
    assembly = replace(net.arcs[0],recipes={g.id:((PACK,1),("engine",1)) for g in net.groups})
    expanded = replace(net,arcs=(assembly,*net.arcs[1:]))
    direct = build_direct(expanded,(profile(),),f.spec,f.costs)
    assignment = assignment_certificate(direct,f.spec,jit_plan(Policy(0,0,1)),f.micro,(profile(),),1)
    assert any("engine" in name for name in direct.model.audit(assignment))


def test_post_original_component_stock_bound_still_checks_locked_material():
    f = fixtures()[1]
    slow = (profile("L1",layer=0),)
    net = f.micro.network()
    bounds = dict(net.inventory_bounds)
    bounds[PROD,CELL[0]] = (0,9)
    direct = build_direct(replace(net,inventory_bounds=bounds),slow,f.spec,f.costs)
    assignment = assignment_certificate(direct,f.spec,jit_plan(Policy(1,0,0)),f.micro,slow,0)
    assert any("locked_bound" in name for name in direct.model.audit(assignment))


def test_uniform_rate_bounds_and_physical_upper_bounds():
    f = next(f for f in fixtures() if f.id == "V20")
    bounds = structural_bounds(f.spec)
    assert (bounds["N"],bounds["P"],bounds["F"]) == (2,2,0)
    assert bounds["component_requirements"] == (20,12,8)


def test_qualification_unknown_rejected_not_zero_delay_imputed():
    f = fixtures()[4]
    spec = replace(f.spec,qualified_receipt_at_0=False)
    with pytest.raises(ValueError,match="qualification"):
        replay(spec,jit_plan(Policy(0,0,1)))


def test_finite_enumerator_rejects_real_scope_and_truncation():
    f = fixtures()[4]
    with pytest.raises(ValueError,match="synthetic"):
        list(enumerate_plans(replace(f.spec,scope="PARAMETRIC_DESIGN_ONLY"),f.costs,"P1"))
    with pytest.raises(RuntimeError,match="no completeness"):
        enumerate_reference(f.spec,f.costs,f.micro,f.profiles,max_visits=1)


def test_static_A_is_only_relaxation_without_formation_time():
    # STATIC_A means prepositioned-inventory comparator, not economic objective A.
    f = next(f for f in fixtures() if f.id == "V07")
    assert exact_micro_recourse(f.micro,profile(),Policy(0,1,0))[0] == 1
    b0 = enumerate_reference(f.spec,f.costs,f.micro,f.profiles)
    assert b0.value == 0  # T1 cannot form within W20 from upstream components.


def test_invalid_profiles_and_negative_or_float_inputs_rejected():
    with pytest.raises(ValueError):
        Costs(-1,F(0)).numeric("P1")
    with pytest.raises(ValueError):
        Costs(0.5,F(0)).numeric("P1")
    with pytest.raises(ValueError):
        Profile("BAD",(1,2),(F(1),F(1,4)),(F(1),)*2,(F(1),)*2)


def test_solver_neutral_serialization_and_no_solver_import():
    f = fixtures()[4]
    payload = build_direct(f.micro.network(),f.profiles,f.spec,f.costs).model.to_dict()
    assert not payload["execution_authorized"]
    assert "gurobipy" not in sys.modules and "sklearn" not in sys.modules
    root = Path(__file__).resolve().parents[1] / "src/prefab_b0_parametric"
    for path in root.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imports = [n.module or "" for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
        imports += [alias.name for n in ast.walk(tree) if isinstance(n,ast.Import) for alias in n.names]
        assert not any(x.startswith(("gurobipy","sklearn","prefab_v25.model")) for x in imports)
        assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ("optimize","fit") for n in ast.walk(tree))

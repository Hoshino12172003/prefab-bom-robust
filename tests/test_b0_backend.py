"""No live SDK: independent arithmetic, mock session, and strict SDK shim tests."""
import ast
import copy
import json
import sys
from dataclasses import asdict,replace
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace
import pytest
from prefab_b0_parametric.direct import build_direct
from prefab_b0_parametric.linear import LinearModel
from prefab_b0_parametric.schema import Costs,Policy
from prefab_b0_parametric.synthetic import fixtures,profile,exposure_costs
from prefab_b0_parametric.verification import enumerate_reference,assignment_certificate
from prefab_b0_parametric.independent_reference import reference
from prefab_b0_parametric.static_a import build_static_a
from prefab_b0_parametric.backend import compile_model,check_primal,bounded_policy_box,GurobiSession,run_with_session,execute_authorized
from prefab_b0_parametric.backend.mapping import identity
from prefab_b0_parametric.backend.runtime import BackendFailure,translate
from prefab_b0_parametric.backend.protocol import solver_config

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "docs/phase22_b0_parametric_prototype/synthetic_instances.json").read_text(encoding="utf-8"))


def raw(f):
    return dict(case_id=f.id,scope="SYNTHETIC_VERIFICATION_ONLY",preparation=asdict(f.spec),costs=asdict(f.costs),
                recourse=asdict(f.micro),profiles=[asdict(p) for p in f.profiles],mode=f.mode)


def expected(result,compiled):
    return dict(service_scaled=result["value"]*compiled["objectives"][0]["scale"],
                cost_scaled=int(result["cost"]*compiled["objectives"][1]["scale"]),R1=result["R1"],
                R0_ranges={"x_"+k:v for k,v in result["R0_ranges"].items()},
                R1_ranges={"x_"+k:v for k,v in result["R1_ranges"].items()})


class WitnessPoolSession:
    """Mock only: filters supplied witnesses,not an LP/MIP solver."""
    def __init__(self,assignments,compiled):
        self.pool = [{compiled["aliases"][k]:int(v) for k,v in a.items()} for a in assignments]
        self.variables,self.rows = {},{}
        self.calls = 0

    def add_variable(self,record):
        self.variables[record["solver_name"]] = record

    def add_row(self,row):
        self.rows[row["name"]] = row

    def remove_row(self,name):
        self.rows.pop(name)

    def set_objective(self,objective):
        self.objective = objective

    def solve(self):
        self.calls += 1
        valid = [a for a in self.pool if all(
            (sum(c*a[k] for k,c in r["terms"].items()) == r["rhs"] if r["sense"] == "=" else
             sum(c*a[k] for k,c in r["terms"].items()) <= r["rhs"]) for r in self.rows.values())]
        if not valid:
            self.answer = dict(status="INFEASIBLE",solution_count=0,values={},objective_bound=None,gap=None)
            return
        score = lambda a:self.objective["constant"]+sum(c*a[k] for k,c in self.objective["terms"].items())
        best = (max if self.objective["sense"] == "max" else min)(valid,key=score)
        self.answer = dict(status="OPTIMAL",solution_count=1,values=best.copy(),objective_value=score(best),
                           objective_bound=score(best),gap=0,solver_runtime=0,nodes=0,mock_not_real_solver=True)

    def snapshot(self):
        return copy.deepcopy(self.answer)

    def statistics(self):
        return dict(variables=len(self.variables),constraints=len(self.rows),nonzeros=sum(len(r["terms"]) for r in self.rows.values()),mock=True)


def pool_for(f):
    direct = build_direct(f.micro.network(),f.profiles,f.spec,f.costs,f.mode)
    compiled = compile_model(direct.model)
    previous = enumerate_reference(f.spec,f.costs,f.micro,f.profiles,f.mode)
    assignments = [assignment_certificate(direct,f.spec,r["plan"],f.micro,f.profiles,r["q"]) for r in previous.references.values()]
    return direct,compiled,WitnessPoolSession(assignments,compiled)


@pytest.mark.parametrize("case",CASES,ids=lambda c:c["case_id"])
def test_independent_unit_paths_agree_without_changing_original_reference(case):
    f = next(f for f in fixtures() if f.id == case["case_id"])
    new = reference(case)
    old = enumerate_reference(f.spec,f.costs,f.micro,f.profiles,f.mode)
    assert (new["value"],new["cost"],new["R1"]) == (f.expected_service,f.expected_cost,tuple((p.C,p.T,p.O) for p in f.expected_policies))
    assert new["R0"] == tuple((p.C,p.T,p.O) for p in old.service_optimal)
    assert new["feasible_trajectories"] == old.feasible_plans
    for x,r in new["records"].items():
        prior = old.references[Policy(*x)]
        assert r["cost"] == prior["cost"] and r["q"] == prior["q"]


def test_independent_reference_does_not_call_production_helpers(monkeypatch):
    import prefab_b0_parametric.preparation as prep
    import prefab_b0_parametric.direct as direct
    import prefab_b0_parametric.verification as verification
    def forbidden(*args,**kwargs):
        raise AssertionError("shared production helper called")
    for obj,name in ((prep,"replay"),(prep,"cost_ledger"),(prep,"structural_bounds"),(direct,"build_direct"),(verification,"exact_micro_recourse")):
        monkeypatch.setattr(obj,name,forbidden)
    assert reference(CASES[4])["R1"] == ((0,0,1),)
    path = ROOT / "src/prefab_b0_parametric/independent_reference.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imports = [n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
    assert set(imports) == {"collections","fractions","itertools"}


@pytest.mark.parametrize("f",fixtures(),ids=lambda f:f.id)
def test_frozen_19_mapping_lex_ranges_and_joint_sets_with_mock_only(f):
    direct,compiled,pool = pool_for(f)
    result = run_with_session(compiled,pool,solver_config(),expected(reference(raw(f)),compiled))
    assert result["joint_set_complete"]
    assert sorted(result["R1_policies"]) == sorted(tuple((p.C,p.T,p.O)) for p in f.expected_policies)
    assert pool.calls == 14+len(bounded_policy_box(compiled))
    assert all(r["snapshot"].get("mock_not_real_solver",r["snapshot"]["status"] == "INFEASIBLE") for r in result["records"])


def test_noninteger_costs_scaled_rows_and_original_exact_witness():
    f = next(f for f in fixtures() if f.id == "V17")
    direct,compiled,pool = pool_for(f)
    assert compiled["objectives"][1]["scale"] == 20
    assert next(r for r in compiled["rows"] if r["source_name"] == "pre_budget")["scale"] == 20
    result = run_with_session(compiled,pool,solver_config())
    assert result["cost_scaled"] == 100 and result["cost_scale"] == 20
    assert direct.model.audit(result["cost_witness"]) == []


def test_original_expression_constants_and_signs_preserved():
    model = LinearModel()
    x = model.var("x",lb=F(1,3),ub=F(5,2))
    model.row("fractional",F(2,3)*x+F(1,7),"<=",F(4,5))
    model.objectives = [("max",x),("min",F(1,11)*x+F(2,13))]
    c = compile_model(model)
    assert c["variables"][0]["lb"] == 1 and c["variables"][0]["ub"] == 2
    r = c["rows"][0]
    assert r["scale"] == 105 and r["terms"] == {"v000000":70} and r["rhs"] == 69
    assert c["objectives"][1]["scale"] == 143 and c["objectives"][1]["constant"] == 22


def test_oversized_scaling_and_continuous_lattice_rejected():
    m = LinearModel()
    x = m.var("x")
    m.row("huge",(2**54)*x,"<=",1)
    m.objectives = [("max",x),("min",x)]
    with pytest.raises(ValueError,match="exact integer"):
        compile_model(m)
    m = LinearModel()
    x = m.var("x",integer=False)
    m.objectives = [("max",x),("min",x)]
    with pytest.raises(ValueError,match="lattice"):
        compile_model(m)


@pytest.mark.parametrize("status",["TIME_LIMIT","MEM_LIMIT","SUBOPTIMAL","INTERRUPTED","NUMERIC","INFEASIBLE"])
def test_uncertified_status_stops_without_next_solve(status):
    _,compiled,pool = pool_for(fixtures()[1])
    original = pool.snapshot
    def bad():
        answer = original()
        answer["status"] = status
        return answer
    pool.snapshot = bad
    with pytest.raises(BackendFailure,match="uncertified") as error:
        run_with_session(compiled,pool,solver_config())
    assert pool.calls == 1 and len(error.value.records) == 1


@pytest.mark.parametrize("field,value",[("objective_bound",123),("gap",0.01),("objective_value",float("nan"))])
def test_bad_bound_gap_or_objective_not_certified(field,value):
    _,compiled,pool = pool_for(fixtures()[1])
    original = pool.snapshot
    def bad():
        answer = original()
        answer[field] = value
        return answer
    pool.snapshot = bad
    with pytest.raises(BackendFailure):
        run_with_session(compiled,pool,solver_config())
    assert pool.calls == 1


def test_fractional_or_inexact_witness_rejected():
    _,compiled,pool = pool_for(fixtures()[1])
    translate(compiled,pool)
    pool.set_objective(compiled["objectives"][0]);pool.solve()
    values = pool.snapshot()["values"]
    values[compiled["aliases"]["x_C"]] = F(1,3)
    with pytest.raises(ValueError,match="integer residual"):
        check_primal(compiled,values)
    values = pool.snapshot()["values"]
    values[compiled["aliases"]["x_C"]] += 1
    with pytest.raises(ValueError):
        check_primal(compiled,values)


def test_reference_mismatch_stops_and_retains_counterexample():
    _,compiled,pool = pool_for(fixtures()[1])
    with pytest.raises(BackendFailure,match="reference mismatch") as error:
        run_with_session(compiled,pool,solver_config(),dict(service_scaled=0,cost_scaled=0))
    assert pool.calls == 1 and error.value.records[0]["snapshot"]["values"]


def test_no_float_cost_tie_and_no_epsilon_weights_new_case_D02():
    f = next(f for f in fixtures() if f.id == "V15")
    f = replace(f,id="D02",costs=Costs(F(0),F(1,1000000000)),spec=replace(f.spec,budget=F(2)))
    _,compiled,pool = pool_for(f)
    exp = expected(reference(raw(f)),compiled)
    result = run_with_session(compiled,pool,solver_config(),exp)
    assert compiled["objectives"][1]["scale"] == 1000000000
    assert result["cost_scaled"] == 1000000000
    assert result["R1_policies"] == [(0,1,0)]
    assert pool.rows["fix_cost"]["rhs"] == 1000000000


def test_same_service_different_costs_new_case_D01():
    f = replace(fixtures()[4],id="D01",profiles=(profile(),))
    _,compiled,pool = pool_for(f)
    result = run_with_session(compiled,pool,solver_config(),expected(reference(raw(f)),compiled))
    assert result["service_scaled"] == 1 and result["cost_scaled"] == 1
    assert result["R0_ranges"]["x_O"] == (0,1) and result["R1_ranges"]["x_O"] == (0,0)
    assert result["R1_policies"] == [(1,0,0)]


def test_marginal_ranges_not_cartesian_joint_optimal_set():
    f = next(f for f in fixtures() if f.id == "V15")
    _,compiled,pool = pool_for(f)
    result = run_with_session(compiled,pool,solver_config())
    assert result["R1_ranges"]["x_T"] == result["R1_ranges"]["x_O"] == (0,1)
    assert (0,1,1) not in result["R1_policies"]
    _,compiled,pool = pool_for(f)
    result = run_with_session(compiled,pool,solver_config(),full_joint_set=False)
    assert result["joint_set_complete"] is False and result["R1_policies"] is None


def test_complete_state_trajectory_export_keeps_all_columns_and_zeros():
    f = fixtures()[4]
    _,compiled,pool = pool_for(f)
    result = run_with_session(compiled,pool,solver_config())
    trace = result["cost_trajectory"]
    assert len(trace["original_columns"]) == len(compiled["variables"])
    assert set(trace["recourse"]) == {p.name for p in f.profiles}
    assert len(trace["preparation_flows"]) == 3*f.spec.window
    assert len(trace["preparation_states"]) == 6*(f.spec.window+1)
    assert set(trace["exposures"]) == {"C","T","O","U","WIP","V"}


def test_real_sdk_named_session_cannot_bypass_authorized_factory():
    with pytest.raises(PermissionError,match="authorized entry"):
        GurobiSession(SimpleNamespace(__name__="gurobipy"),object())


def test_reference_and_backend_code_hash_bindings_refuse_before_sdk():
    f = fixtures()[0]
    model = build_direct(f.micro.network(),f.profiles,f.spec,f.costs).model
    compiled,config = compile_model(model),solver_config()
    target = expected(reference(raw(f)),compiled)
    auth = dict(execution_authorized=True,allowed_model_sha256=[compiled["model_sha256"]],
        solver_config_sha256=identity(config),allowed_reference_sha256={compiled["model_sha256"]:identity(target)},backend_code_sha256="wrong")
    with pytest.raises(PermissionError,match="backend source"):
        execute_authorized(model,config,auth,ROOT / "docs/phase22_b0_backend_acceptance/UNCREATED_CODE_TEST",target)
    assert "gurobipy" not in sys.modules


@pytest.mark.parametrize("case",CASES,ids=lambda c:c["case_id"])
def test_static_A_is_same_account_relaxation_and_B0_witness_embeds(case):
    f = next(f for f in fixtures() if f.id == case["case_id"])
    b0,a = reference(case),reference(case,static_a=True)
    assert a["value"] >= b0["value"]
    direct = build_direct(f.micro.network(),f.profiles,f.spec,f.costs,f.mode)
    static = build_static_a(f.micro.network(),f.profiles,f.spec,f.costs,f.mode)
    prior = enumerate_reference(f.spec,f.costs,f.micro,f.profiles,f.mode)
    for record in prior.references.values():
        values = assignment_certificate(direct,f.spec,record["plan"],f.micro,f.profiles,record["q"])
        embedded = {k:values[k] for k in static.model.variables}
        assert static.model.audit(embedded) == []
        assert static.refs["cost"].value(embedded) == record["cost"]


def test_static_A_overestimates_short_window_and_can_be_equal():
    short = next(c for c in CASES if c["case_id"] == "V07")
    assert reference(short)["value"] == 0 and reference(short,static_a=True)["value"] == 1
    free = next(c for c in CASES if c["case_id"] == "V15")
    assert reference(free)["R1"] == reference(free,static_a=True)["R1"]


def test_P1_P2_zero_added_costs_and_P0_reconstruction():
    f = fixtures()[4]
    p1 = reference(raw(f))
    p2f = replace(f,costs=exposure_costs(f.costs.alpha,f.costs.beta),mode="P2")
    p2 = reference(raw(p2f))
    p0 = reference(raw(replace(f,mode="P0")))
    for r in (p0,p2):
        assert (r["value"],r["cost"],r["R0"],r["R1"]) == (p1["value"],p1["cost"],p1["R0"],p1["R1"])


@pytest.mark.parametrize("window",[19,20,21,22,23])
def test_independent_projection_reconstruction_new_D03_family(window):
    from prefab_b0_parametric import Plan,replay
    base = fixtures()[4]
    f = replace(base,id="D03_W"+str(window),spec=replace(base.spec,window=window,supply=2,components=(20,12,8),
                production=2,transport=2,budget=F(6)),profiles=(profile(),),
                micro=replace(base.micro,dues=(3,3),production_caps=(2,2,2),transport_caps=(2,2,2)))
    p1 = reference(raw(f))
    p0 = reference(raw(replace(f,mode="P0")))
    assert set(p0["records"]) == set(p1["records"])
    assert (p0["value"],p0["cost"],p0["R0"],p0["R1"]) == (p1["value"],p1["cost"],p1["R0"],p1["R1"])
    for x,r in p0["records"].items():
        assert replay(f.spec,Plan(*r["events"])).policy == Policy(*x)


@pytest.mark.parametrize("case",CASES,ids=lambda c:"D04_ZERO_"+c["case_id"])
def test_zero_exposure_cost_P1_P2_all_original_input_templates(case):
    original = next(f for f in fixtures() if f.id == case["case_id"])
    p1f = replace(original,id="D04_P1_"+original.id,mode="P1",costs=Costs(original.costs.alpha,original.costs.beta))
    p2f = replace(original,id="D04_P2ZERO_"+original.id,mode="P2",costs=exposure_costs(original.costs.alpha,original.costs.beta))
    p1,p2 = reference(raw(p1f)),reference(raw(p2f))
    assert set(p1["records"]) == set(p2["records"])
    assert (p1["value"],p1["cost"],p1["R0"],p1["R1"]) == (p2["value"],p2["cost"],p2["R0"],p2["R1"])


def test_authorization_false_refuses_before_sdk_import_or_directory_creation(monkeypatch):
    tmp_path = ROOT / "docs/phase22_b0_backend_acceptance/UNCREATED_GATE_TEST"
    assert not tmp_path.exists()
    model = build_direct(fixtures()[0].micro.network(),fixtures()[0].profiles,fixtures()[0].spec,fixtures()[0].costs).model
    import prefab_b0_parametric.backend.runtime as runtime
    def forbidden(*args,**kwargs):
        raise AssertionError("SDK import attempted")
    monkeypatch.setattr(runtime.importlib,"import_module",forbidden)
    with pytest.raises(PermissionError,match="FALSE"):
        execute_authorized(model,solver_config(),{"execution_authorized":False},tmp_path / "uncreated")
    assert not (tmp_path / "uncreated").exists()
    assert "gurobipy" not in sys.modules


def test_tampered_model_or_configuration_refuses_before_sdk():
    tmp_path = ROOT / "docs/phase22_b0_backend_acceptance/UNCREATED_IDENTITY_TEST"
    assert not tmp_path.exists()
    f = fixtures()[0]
    model = build_direct(f.micro.network(),f.profiles,f.spec,f.costs).model
    with pytest.raises(PermissionError,match="identity"):
        execute_authorized(model,solver_config(),{"execution_authorized":True,"allowed_model_sha256":[],"solver_config_sha256":"wrong"},tmp_path)


def test_missing_independent_reference_cannot_start_real_backend():
    f = fixtures()[0]
    model = build_direct(f.micro.network(),f.profiles,f.spec,f.costs).model
    compiled,config = compile_model(model),solver_config()
    auth = dict(execution_authorized=True,allowed_model_sha256=[compiled["model_sha256"]],solver_config_sha256=identity(config))
    with pytest.raises(ValueError,match="independent synthetic reference"):
        execute_authorized(model,config,auth,ROOT / "docs/phase22_b0_backend_acceptance/UNCREATED_REFERENCE_TEST")
    assert "gurobipy" not in sys.modules


def test_mutated_original_spec_identity_rejected_before_mock_calls():
    _,compiled,pool = pool_for(fixtures()[0])
    compiled["original"]["metadata"]["scope"] = "MUTATED"
    with pytest.raises(ValueError,match="identity changed"):
        run_with_session(compiled,pool,solver_config())
    assert pool.calls == 0 and not pool.variables


def test_sdk_shim_mapping_only_no_live_sdk():
    class FakeExpr:
        def __init__(self,coefs,variables,constant=0):
            self.terms = dict(zip((v.name for v in variables),coefs));self.constant=constant
        def __eq__(self,rhs): return ("=",self.terms,rhs-self.constant)
        def __le__(self,rhs): return ("<=",self.terms,rhs-self.constant)
        def __add__(self,n):
            value = copy.copy(self);value.constant += n;return value
    class FakeNative:
        def __init__(self): self.variables={};self.rows={};self.mock_calls=0
        def addVar(self,**kw):
            v=SimpleNamespace(name=kw["name"],X=0);self.variables[kw["name"]]=kw;return v
        def addConstr(self,comparison,name): self.rows[name]=comparison;return name
        def setObjective(self,expr,sense): self.objective=(expr,sense)
        def optimize(self): self.mock_calls+=1
        def remove(self,name): self.rows.pop(name)
        def update(self): pass
    sdk=SimpleNamespace(LinExpr=FakeExpr,GRB=SimpleNamespace(INTEGER="I",INFINITY=1e100,MAXIMIZE=-1,MINIMIZE=1))
    native=FakeNative();session=GurobiSession(sdk,native)
    f=fixtures()[1];compiled=compile_model(build_direct(f.micro.network(),f.profiles,f.spec,f.costs).model)
    translate(compiled,session)
    assert len(native.variables)==len(compiled["variables"]) and len(native.rows)==len(compiled["rows"])
    for r in compiled["rows"]:
        assert native.rows[r["solver_name"]] == (r["sense"],r["terms"],r["rhs"])
    session.set_objective(compiled["objectives"][1])
    assert native.objective[0].terms == compiled["objectives"][1]["terms"]
    session.solve()
    assert native.mock_calls == 1 and "gurobipy" not in sys.modules

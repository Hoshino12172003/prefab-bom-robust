"""Automotive policy/independent certification tests, no live optimizer."""
import copy
import json
import sys
import tempfile
from dataclasses import asdict
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_b0_backend import pool_for
from prefab_b0_parametric.synthetic import fixtures
from prefab_b0_parametric.verification import enumerate_reference,assignment_certificate
from prefab_b0_parametric.direct import build_direct
from prefab_b0_parametric.backend.mapping import compile_model,identity
from prefab_b0_mechanism.case_adapter import load_automotive_case,network_payload
from prefab_b0_mechanism.execution.certification import certify_witness,certify_optimum,CertificationError
from prefab_b0_mechanism.execution.controller import automotive_policy,candidate_face,probe_joint_face,synthetic_policy
from prefab_b0_mechanism.execution.legacy_recourse import compare_recourse
from prefab_b0_mechanism.execution.storage import atomic_json,CheckpointStore,verify_fixed_source,digest
from prefab_b0_mechanism.execution.runner import execute_authorized,check_resources,ScopedSession
from prefab_b0_mechanism.execution.queue import TemplateCache

ROOT=Path(__file__).resolve().parents[1]


def context_for(f):
    return json.loads(json.dumps(dict(network=network_payload(f.micro.network()),preparation=asdict(f.spec),
        costs=asdict(f.costs),profiles=[asdict(p) for p in f.profiles],mode=f.mode),default=str))


def reference_values(f):
    direct=build_direct(f.micro.network(),f.profiles,f.spec,f.costs,f.mode)
    ref=enumerate_reference(f.spec,f.costs,f.micro,f.profiles,f.mode)
    record=ref.references[ref.cost_optimal[0]]
    values=assignment_certificate(direct,f.spec,record["plan"],f.micro,f.profiles,record["q"])
    return direct,{k:int(v) for k,v in values.items()}


@pytest.fixture
def io_dir():
    with tempfile.TemporaryDirectory(prefix="io_test_",dir=ROOT / "docs/phase22_b0_automotive_execution") as folder:
        yield Path(folder)


@pytest.fixture(scope="module")
def case():
    return load_automotive_case(ROOT,ROOT.parent / "2020_dataset_OfAutomotiveProductionNetwork.xlsb")


@pytest.mark.parametrize("f",fixtures(),ids=lambda f:f.id)
def test_independent_full_witness_accounting_on_all_original_fixtures(f):
    direct,values=reference_values(f)
    report=certify_witness(context_for(f),values)
    assert report["exact_cost"] == str(f.expected_cost)
    assert report["worst_feasible_service"] == f.expected_service


@pytest.mark.parametrize("f",fixtures(),ids=lambda f:f.id)
def test_automotive_strategy_lex_ranges_and_aggregate_bounds_with_mock_pool(f):
    direct,compiled,pool=pool_for(f)
    result=automotive_policy(compiled,pool,context_for(f),dict(task_id="MOCK_"+f.id,kind="OPTIMIZATION",R0_range_calls=0,maximum_optimizer_calls=12))
    assert len(result["records"]) == pool.calls == 12
    assert F(result["cost_scaled"],result["cost_scale"]) == f.expected_cost
    assert result["service_scaled"] == f.expected_service
    assert set(result["R1_aggregate_ranges"]) == {"N","P"}
    assert result["fixed_preparation_source"]["selection"].startswith("SECONDARY_COST_WITNESS")


@pytest.mark.parametrize("variable,code",[("post|NR|K|1","L1_CUMULATIVE_FLOOR"),
    ("pre|T|0","PRE_STATE_BALANCE"),("pre_component|componment_battery2|0","PRE_COMPONENT_BALANCE"),
    ("H_U","EXPOSURE_AREA"),("pre|p|-2","PRE_TOTAL"),
    ("post|NR|I|zp7|BEV|1","POST_MATERIAL_BALANCE")])
def test_bad_witnesses_have_specific_location_codes(variable,code):
    f=fixtures()[3];_,values=reference_values(f);values[variable]+=1
    with pytest.raises(CertificationError) as exc:
        certify_witness(context_for(f),values)
    assert code in {v["code"] for v in exc.value.violations}


def test_nonanticipativity_violation_detected():
    f=fixtures()[4];_,values=reference_values(f)
    with pytest.raises(CertificationError) as exc:
        certify_witness(context_for(f),values,scenario_preparation={"L1":{"x_O":999}})
    assert "NONANTICIPATIVITY" in {v["code"] for v in exc.value.violations}


def test_double_cost_and_duplicate_charge_rejected():
    f=fixtures()[14];_,values=reference_values(f);context=context_for(f)
    with pytest.raises(CertificationError) as exc:
        certify_witness(context,values,reported_cost=str(2*f.expected_cost))
    assert "COST_ACCOUNT_OR_DOUBLE_COUNT" in {v["code"] for v in exc.value.violations}
    context["costs"]["charges"].append(context["costs"]["charges"][0])
    with pytest.raises(CertificationError) as exc:
        certify_witness(context,values)
    assert "DUPLICATED_COST_STATE" in {v["code"] for v in exc.value.violations}


@pytest.mark.parametrize("status",["TIME_LIMIT","MEM_LIMIT","SUBOPTIMAL","INTERRUPTED"])
def test_nonoptimal_records_never_certified(status):
    snap=dict(status=status,solution_count=1,gap=0,objective_value=1,objective_bound=1)
    with pytest.raises(CertificationError):
        certify_optimum(snap,dict(terms={"x":1},constant=0,scale=1,sense="max"),{"x":1})


def test_cost_lattice_is_integer_scaled_not_a_float_equality():
    obj=dict(terms={"a":10**9,"b":1},constant=0,scale=10**9,sense="min")
    snap=dict(status="OPTIMAL",solution_count=1,gap=0,objective_value=10**9+1,objective_bound=10**9+1)
    cert=certify_optimum(snap,obj,dict(a=1,b=1))
    assert cert["unscaled_value"] == "1000000001/1000000000"
    snap["objective_bound"]=10**9
    with pytest.raises(CertificationError):
        certify_optimum(snap,obj,dict(a=1,b=1))


def test_checkpoint_roundtrip_rejects_corruption_and_identity(io_dir):
    store=CheckpointStore(io_dir / "cp.json","task-a")
    payload=dict(task_identity="task-a",status="RUNNING",phase="READY_NEXT_STAGE",records=[])
    store.write(payload);assert store.load() == payload
    with pytest.raises(ValueError):
        CheckpointStore(store.path,"other-task").load()
    raw=json.loads(store.path.read_text());raw["payload"]["records"].append("tampered")
    store.path.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        store.load()


def test_unknown_interrupted_optimize_is_not_automatically_retried(io_dir):
    store=CheckpointStore(io_dir / "cp.json","a")
    store.write(dict(task_identity="a",phase="SOLVER_RUNNING",status="RUNNING"))
    with pytest.raises(ValueError,match="manual review"):
        store.load()


def test_atomic_windows_retry_is_finite_and_preserves_closed_handles(io_dir):
    import os
    attempts=[];waits=[]
    def replace(a,b):
        attempts.append((str(a),str(b)))
        if len(attempts) < 3:
            error=PermissionError("transient");error.winerror=5;raise error
        os.replace(a,b)
    atomic_json(io_dir / "x.json",dict(ok=True),replace=replace,sleep=waits.append)
    assert waits == [0.1,0.2] and json.loads((io_dir / "x.json").read_text())["ok"]
    assert len({a for a,b in attempts}) == 1


def test_persistent_windows_retry_and_nonretry_error_stop(io_dir):
    calls=[]
    def replace(a,b):
        calls.append(1);error=PermissionError("busy");error.winerror=5;raise error
    with pytest.raises(PermissionError):
        atomic_json(io_dir / "x.json",{},replace=replace,sleep=lambda n:None)
    assert len(calls) == 7
    with pytest.raises(FileNotFoundError):
        atomic_json(io_dir / "y.json",{},replace=lambda a,b:(_ for _ in ()).throw(FileNotFoundError()),sleep=lambda n:None)


def test_real_windows_atomic_replace_and_unique_temporary_names(io_dir):
    atomic_json(io_dir / "state.json",dict(a=1));atomic_json(io_dir / "state.json",dict(a=2))
    assert json.loads((io_dir / "state.json").read_text())["a"] == 2
    assert not list(io_dir.glob("*.tmp"))


def test_resume_does_not_repeat_certified_optimizer_stages():
    f=fixtures()[3];_,compiled,pool=pool_for(f);context=context_for(f)
    task=dict(task_id="MOCK",kind="OPTIMIZATION",R0_range_calls=0,maximum_optimizer_calls=12)
    first=automotive_policy(compiled,pool,context,task)
    _,_,fresh=pool_for(f)
    second=automotive_policy(compiled,fresh,context,task,saved_records=first["records"][:5])
    assert fresh.calls == 7 and second["cost_scaled"] == first["cost_scaled"]
    _,_,no_calls=pool_for(f)
    automotive_policy(compiled,no_calls,context,task,saved_records=first["records"])
    assert no_calls.calls == 0


def test_fixed_source_requires_full_identity_and_frozen_selection():
    source=dict(task_id="OPT_A",certified=True,preparation_values=dict(x_C=1),selection="SECONDARY_COST_WITNESS_FROZEN_NOT_RESELECTED_FOR_EVALUATION")
    assert verify_fixed_source(source,"OPT_A",identity(source)) == dict(x_C=1)
    for task,sha in (("OTHER",identity(source)),("OPT_A","bad")):
        with pytest.raises(ValueError):
            verify_fixed_source(source,task,sha)


def test_conditional_joint_set_never_subsamples_large_faces():
    f=fixtures()[0];context=context_for(f)
    context["mode"]="A";context["preparation"]["allowed"]=[True,True,True]
    context["costs"]["alpha"]=context["costs"]["beta"]="0"
    ranges={"x_"+s:[0,30] for s in ("C","T","O")}
    face=candidate_face(ranges,context,30,1)
    assert not face["probes_allowed"] and face["candidates"] == []
    with pytest.raises(ValueError):
        candidate_face(ranges,context,30,1,limit=1000)


def test_joint_probe_removes_temporary_policy_rows():
    f=next(f for f in fixtures() if f.id == "V15")
    _,compiled,pool=pool_for(f)
    parent=dict(service_scaled=1,cost_scaled=1)
    result=probe_joint_face(compiled,pool,context_for(f),parent,[(0,0,1),(0,1,0)])
    assert len(result["R1_joint_policies"]) == 2
    assert not any(k.startswith("probe_") for k in pool.rows)


def test_authorization_false_prevents_all_real_imports_and_file_creation(io_dir,monkeypatch):
    import importlib
    monkeypatch.setattr(importlib,"import_module",lambda *a:(_ for _ in ()).throw(AssertionError("SDK import attempted")))
    with pytest.raises(PermissionError):
        execute_authorized(None,None,None,None,dict(execution_authorized=False),io_dir / "never",io_dir / "never-stage",ROOT)
    assert not (io_dir / "never").exists()
    assert "gurobipy" not in sys.modules


def test_real_session_factory_cannot_be_bypassed():
    with pytest.raises(PermissionError):
        ScopedSession(SimpleNamespace(__name__="gurobipy"),None)


def test_frozen_resource_gate():
    cfg=dict(available_OS_RAM_start_gate_bytes=8*2**30,available_disk_start_gate_bytes=2*2**30)
    check_resources(cfg,9*2**30,3*2**30)
    with pytest.raises(RuntimeError):
        check_resources(cfg,7*2**30,3*2**30)


def test_model_template_copies_prevent_objective_and_bound_pollution():
    f=fixtures()[0];direct,_=reference_values(f);cache=TemplateCache()
    a=cache.get("same",lambda:direct.model);a.variables["x_C"]["ub"]=0;a.objectives=[]
    b=cache.get("same",lambda:None)
    assert b.variables["x_C"]["ub"] != 0 and len(b.objectives) == 2


def test_original_recourse_coefficient_equality_is_more_than_row_counts(case):
    from prefab_b0_parametric.schema import Preparation,Costs
    pre=Preparation(22,215,215,215,F(215),(2150,1290,860))
    names={p.name:p for p in case.profiles}
    for name in ("NR","L1_S1_MEDIUM_GRADUAL","L2_S3_LONG_GRADUAL","L3_S2_SHORT_ABRUPT"):
        proof,_,_=compare_recourse(ROOT,case.network,(names[name],),pre,Costs(F(1,4),F(1,10)))
        assert proof["exact_row_multiset_equal"] and proof["exact_column_domains_equal"]
    assert "gurobipy" not in sys.modules and "prefab_v25.model" not in sys.modules


def test_synthetic_strategy_cannot_drop_its_independent_reference():
    with pytest.raises(ValueError):
        synthetic_policy(None,None,None,None)


@pytest.fixture(scope="module")
def automotive_zero(case):
    from prefab_b0_mechanism.execution.task_model import task_model
    tasks=json.loads((ROOT / "docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json").read_text(encoding="utf-8"))
    task=next(t for t in tasks if t["kind"] == "OPTIMIZATION" and t["model"] == "P1" and list(t["scenario_ids"]) == ["NR"])
    model,context=task_model(case,task)
    values=dict.fromkeys(model.variables,0)
    leads={a.key:a.lead for a in case.network.arcs}
    for node,item in case.network.state_keys():
        for t in case.network.periods:
            values[f"post|NR|I|{node}|{item}|{t}"]=case.network.initial.get((node,item),0)+sum(
                q for origin,dest,product,s,q in case.network.historical if (dest,product) == (node,item) and s+leads[origin,dest] <= t
                and s+leads[origin,dest] >= case.network.periods[0])
    assert not model.audit(values)
    return model,context,values


def test_actual_3003_case_zero_buffer_witness_retains_normal_inventory_and_history(automotive_zero):
    model,context,values=automotive_zero
    report=certify_witness(context,values)
    assert report["epigraph"] == 0 and report["exact_cost"] == "0"
    assert report["checked_columns"] == len(model.variables)
    assert any(v > 0 for k,v in values.items() if k.startswith("post|NR|I|"))


def test_actual_normal_stock_is_not_free_protective_buffer(automotive_zero):
    _,context,original=automotive_zero;values=original.copy()
    key=next(k for k,v in values.items() if k.startswith("post|NR|I|") and v > 0)
    values[key]=0
    with pytest.raises(CertificationError) as exc:
        certify_witness(context,values)
    assert any(v["code"] == "POST_MATERIAL_BALANCE" and v.get("scenario") == "NR" for v in exc.value.violations)


def test_actual_risk_capacity_violation_reports_period_and_resource(automotive_zero):
    _,context,original=automotive_zero;values=original.copy()
    values["post|NR|q|battery-supplier_prod|battery-supplier_inv|BEV|61"]=295
    with pytest.raises(CertificationError) as exc:
        certify_witness(context,values)
    assert any(v["code"] == "POST_RISK_CAPACITY" and v["period"] == 61 for v in exc.value.violations)


def test_actual_order_group_identity_violation_detected(automotive_zero):
    _,context,values=automotive_zero;context=copy.deepcopy(context)
    context["network"]["groups"][0]["orders"][0]["due"]+=1
    with pytest.raises(CertificationError) as exc:
        certify_witness(context,values)
    assert "ORDER_GROUP_EQUIVALENCE" in {v["code"] for v in exc.value.violations}


def test_checkpoint_valid_artifact_hash_is_required(io_dir):
    artifact=io_dir / "result.json";artifact.write_text("good")
    store=CheckpointStore(io_dir / "cp.json","a")
    store.write(dict(task_identity="a",phase="COMPLETE",status="CERTIFIED",artifact_sha256={str(artifact):digest(artifact)}))
    artifact.write_text("changed")
    with pytest.raises(ValueError,match="artifact"):
        store.load()


def test_queue_revokes_independent_grant_even_on_startup_identity_failure(io_dir):
    from prefab_b0_mechanism.execution.queue import run_queue
    run=io_dir / "runs" / "one";run.mkdir(parents=True)
    auth=run / "authorization.json";auth.write_text(json.dumps(dict(execution_authorized=True,configuration_sha256="wrong")))
    with pytest.raises(PermissionError):
        run_queue(io_dir,dict(allowed_output_relative_parent="runs"),auth,run,io_dir / "unused",[])
    assert json.loads(auth.read_text())["execution_authorized"] is False
    assert len(list(run.glob("queue_failure_*.json"))) == 1
    assert "gurobipy" not in sys.modules


def test_runner_mock_native_archive_checkpoint_and_no_duplicate_solve(io_dir,monkeypatch):
    import gzip
    from prefab_b0_parametric.linear import LinearModel,Expr
    from prefab_b0_mechanism.execution import runner
    native_calls=[]
    class Env:
        def __init__(self,**kwargs): self.params={}
        def __enter__(self): return self
        def __exit__(self,*args):
            with Path(self.params["LogFile"]).open("a") as stream: stream.write("ENV_CLOSED")
        def setParam(self,k,v): self.params[k]=v
        def start(self): Path(self.params["LogFile"]).write_text("MOCK_NATIVE_LOG\n")
    class Native:
        def __init__(self,*args,**kwargs): self.params={}
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def setParam(self,k,v): self.params[k]=v
        def getParamInfo(self,k): return None,None,self.params[k]
        def optimize(self): native_calls.append("MOCK_ONLY")
        def write(self,path): Path(path).write_bytes(b"MOCK_MPS_NOT_AN_ACTUAL_SOLVER_EXPORT")
    sdk=SimpleNamespace(__name__="gurobipy",gurobi=SimpleNamespace(version=lambda:(13,0,1)),Env=Env,Model=Native)
    monkeypatch.setattr(runner.importlib,"import_module",lambda name:sdk)
    def policy(compiled,session,context,task,**callbacks):
        session.solve()
        record=dict(stage="primary_service",objective={},snapshot=dict(status="MOCK_ONLY",values={}))
        callbacks["raw_commit"](record)
        record["physical_certificate"]={"mock":True}
        callbacks["commit"](record,[record])
        return dict(service_scaled=0,service_scale=1,independently_certified=True,records=[record],mock_only=True)
    monkeypatch.setattr(runner,"automotive_policy",policy)
    model=LinearModel();z=model.var("Z",ub=0);model.objectives=[("max",z),("min",Expr())]
    context=dict(network_identity="MOCK_NETWORK",risk_catalog_sha256="MOCK_RISKS")
    task=dict(task_id="MOCK_ANCHOR",kind="OPTIMIZATION",maximum_optimizer_calls=1)
    config=dict(anchor_order=[task["task_id"]],context_sha256_by_task={task["task_id"]:identity(context)},
        available_OS_RAM_start_gate_bytes=1,available_disk_start_gate_bytes=1,required_solver_version=[13,0,1],gurobi_parameters=dict(Threads=1))
    auth=dict(execution_authorized=True,configuration_sha256=identity(config),task_sha256={task["task_id"]:identity(task)},
        source_code_sha256=runner.source_code_identity(ROOT),network_identity="MOCK_NETWORK",risk_catalog_sha256="MOCK_RISKS")
    with tempfile.TemporaryDirectory(prefix="b0_automotive_mock_",dir=Path("D:/")) as staging:
        result=runner.execute_authorized(model,context,task,config,auth,io_dir,Path(staging),ROOT)
        assert result["mock_only"] and native_calls == ["MOCK_ONLY"]
        archived=Path(result["artifact_directory"])
        with gzip.open(archived / "original_spec.json.gz","rt",encoding="utf-8") as stream:
            assert json.load(stream) == model.to_dict()
        with gzip.open(archived / "variable_aliases.json.gz","rt",encoding="utf-8") as stream:
            assert "Z" in json.load(stream)["columns"]
        assert (archived / "solver.log").read_text().endswith("ENV_CLOSED")
        with gzip.open(archived / "primary_service.mps.gz","rb") as stream:
            assert stream.read() == b"MOCK_MPS_NOT_AN_ACTUAL_SOLVER_EXPORT"
        runner.execute_authorized(model,context,task,config,auth,io_dir,Path(staging),ROOT)
        assert native_calls == ["MOCK_ONLY"]
        assert not list(Path(staging).iterdir())
    assert "gurobipy" not in sys.modules


def test_independent_certifier_imports_only_standard_library():
    import ast
    path=ROOT / "src/prefab_b0_mechanism/execution/certification.py"
    tree=ast.parse(path.read_text(encoding="utf-8"))
    names={n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}
    names.update(alias.name for n in ast.walk(tree) if isinstance(n,ast.Import) for alias in n.names)
    assert names <= {"math","fractions","functools"}


def test_fixed_evaluation_template_reuse_does_not_leak_fixings(case,automotive_zero):
    from prefab_b0_mechanism.execution.task_model import task_model
    _,_,values=automotive_zero
    tasks=json.loads((ROOT / "docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json").read_text(encoding="utf-8"))
    task=next(t for t in tasks if t["kind"] == "FIXED_PREPARATION_EVALUATION" and t["scenario_ids"] == ["NR"])
    source=dict(task_id=task["first_stage_source"].split("::")[0],certified=True,
        preparation_values={k:v for k,v in values.items() if not k.startswith("post|") and k != "Z"},
        selection="SECONDARY_COST_WITNESS_FROZEN_NOT_RESELECTED_FOR_EVALUATION")
    cache=TemplateCache()
    first,_=task_model(case,task,source=source,source_sha256=identity(source),template_cache=cache)
    second,_=task_model(case,task,source=source,source_sha256=identity(source),template_cache=cache)
    assert first.to_dict() == second.to_dict()
    assert len(cache.items) == 1
    assert sum(n.startswith("fixed_preparation|") for n,e,s in first.rows) == len(source["preparation_values"])

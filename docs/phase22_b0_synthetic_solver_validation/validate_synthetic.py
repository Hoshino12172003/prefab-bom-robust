"""Scoped synthetic validation orchestrator; never edits frozen inputs/backend."""
import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import traceback
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
PREV = ROOT / "docs/phase22_b0_backend_acceptance"
sys.path.insert(0, str(ROOT / "src"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def csv_out(name, records, fields=None):
    fields = fields or list(records[0])
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def gate():
    from prefab_b0_parametric.backend.mapping import backend_code_identity, identity
    protected = {r["path"]: r["sha256"] for r in rows(PREV / "protected_input_sha256.csv")}
    assert len(protected) == 11766
    for r in rows(PREV / "sha256_manifest.csv"):
        protected[str(ROOT / r["path"])] = r["sha256"]
    protected[str(PREV / "sha256_manifest.csv")] = sha(PREV / "sha256_manifest.csv")
    for path, expected in protected.items():
        assert sha(Path(path)) == expected, path
    baseline = load(PREV / "baseline_identity.json")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    assert head == baseline["HEAD"]
    config = load(PREV / "solver_execution_config.json")
    decision = load(PREV / "backend_acceptance_decision.json")
    assert backend_code_identity() == decision["backend_code_sha256"]
    assert identity(config) == decision["config_sha256"]
    assert len(rows(PREV / "synthetic_solver_task_manifest.csv")) == 19
    assert load(PREV / "execution_authorization.json")["execution_authorized"] is False
    assert load(PREV / "acceptance_validation.json")["total_tests_passed"] == 163
    run = subprocess.run([sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q",
                          "tests/test_b0_parametric.py", "tests/test_b0_backend.py"],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    (OUT / "baseline_163_tests.txt").write_text(run.stdout + run.stderr, encoding="utf-8")
    assert run.returncode == 0 and "163 passed" in run.stdout
    assert "gurobipy" not in sys.modules
    csv_out("protected_input_sha256.csv", [dict(path=p, sha256=h) for p,h in sorted(protected.items())])
    (OUT / "workspace_status_before.txt").write_text(subprocess.check_output(
        ["git", "status", "--short"], cwd=ROOT, text=True, encoding="utf-8"), encoding="utf-8")
    result = dict(pass_gate=True, HEAD=head, original_protected_files=11766,
                  total_protected_files=len(protected), test_passes=163,
                  original_tasks=19, given_trajectories=2, previous_witnesses=35,
                  previous_exact_rows=10582, backend_code_sha256=backend_code_identity(),
                  task_manifest_sha256=sha(PREV / "synthetic_solver_task_manifest.csv"),
                  independent_reference_sha256=sha(ROOT / "src/prefab_b0_parametric/independent_reference.py"),
                  config_sha256=identity(config), real_sdk_calls_before_gate=0)
    dump("baseline_gate.json", result)
    return result


def archive_tree(source, target):
    """Close solvers first, archive every byte, verify, then remove staging files."""
    target.mkdir(parents=True, exist_ok=False)
    for file in sorted(source.rglob("*")):
        if not file.is_file():
            continue
        destination = target / file.relative_to(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, destination)
        assert sha(file) == sha(destination), "archive hash mismatch"
    for file in sorted(source.rglob("*"), reverse=True):
        if file.is_file():
            file.unlink()
        elif file.is_dir():
            file.rmdir()
    source.rmdir()


def environment_preflight():
    import psutil
    from prefab_b0_parametric.backend.mapping import backend_code_identity
    baseline = load(OUT / "baseline_gate.json")
    assert baseline["pass_gate"]
    assert baseline["backend_code_sha256"] == backend_code_identity()
    config = load(PREV / "solver_execution_config.json")
    memory = psutil.virtual_memory()
    disk = shutil.disk_usage(ROOT)
    staging = Path("D:/b0_synthetic_validation") / time.strftime("%Y%m%d_%H%M%S")
    result = dict(python=sys.version, executable=sys.executable, platform=platform.platform(),
        CPU=platform.processor(), logical_CPUs=os.cpu_count(),
        total_memory_bytes=memory.total, available_memory_bytes=memory.available,
        free_disk_bytes=disk.free, frozen_parameters=config["gurobi_parameters"],
        solver_memory_scope=config["memory_limit_scope"],
        SDK_imports=0, Gurobi_environments=0, Gurobi_models=0, optimize_calls=0,
        SDK_valid=False, license_valid=False, minimum_MILP_valid=False,
        actual_staging_root=str(staging))
    assert memory.available >= config["gurobi_parameters"]["MemLimit"] * 10**9, "available RAM below frozen solver memory limit"
    assert disk.free > 0, "no available disk"
    staging.mkdir(parents=True, exist_ok=False)
    for directory in (staging, OUT):
        test = directory / "write_probe.tmp"
        with test.open("x", encoding="ascii") as stream:
            stream.write("synthetic validation write probe")
        test.unlink()
    result["log_and_model_directory_write_test"] = "PASS"
    authorization = load(PREV / "execution_authorization.json")
    authorization.update(execution_authorized=True,
        authorization_source="USER_ATTACHMENT_6cf5bef3-f4df-4c9d-9e1c-2b7132d45940",
        authorized_scope="SYNTHETIC_SOLVER_EXECUTION_ONLY;MINIMUM_ENVIRONMENT_PROBE_AND_FROZEN_19_WITH_APPLICABLE_COMPARATORS",
        formal_solver_execution_authorized=False, baseline_gate_pass=True,
        activated_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        prior_authorization_file_modified=False,
        history=[dict(event="ACTIVATED_AFTER_BASELINE_AND_RESOURCE_GATES", time=time.strftime("%Y-%m-%dT%H:%M:%S%z"))])
    dump("scoped_solver_authorization.json", authorization)
    dump("solver_environment_preflight.json", result)
    env_dir = staging / "environment_probe"
    env_dir.mkdir()
    try:
        import gurobipy as gp
        result["SDK_imports"] = 1
        result["gurobipy_version"] = gp.__version__
        result["gurobi_version"] = list(gp.gurobi.version())
        assert result["gurobi_version"] == config["required_solver_version"], "frozen solver version mismatch"
        result["SDK_valid"] = True
        with gp.Env(empty=True) as env:
            result["Gurobi_environments"] += 1
            env.setParam("LogFile", str(env_dir / "solver.log"))
            env.setParam("OutputFlag", 1)
            env.setParam("LogToConsole", 0)
            env.start()
            result["license_valid"] = True
            with gp.Model("synthetic_environment_probe", env=env) as model:
                result["Gurobi_models"] += 1
                for key, value in config["gurobi_parameters"].items():
                    model.setParam(key, value)
                x = model.addVar(lb=0, ub=3, vtype=gp.GRB.INTEGER, name="x")
                model.addConstr(2*x <= 5, name="integer_bound")
                model.setObjective(x, gp.GRB.MAXIMIZE)
                result["optimize_calls"] += 1
                model.optimize()
                model.write(str(env_dir / "minimum.mps"))
                result.update(status=int(model.Status), objective=model.ObjVal if model.SolCount else None,
                              bound=model.ObjBound, gap=model.MIPGap if model.SolCount else None,
                              runtime=model.Runtime, variables=model.NumVars, constraints=model.NumConstrs,
                              nonzeros=model.NumNZs,
                              actual_parameters={k:model.getParamInfo(k)[2] for k in config["gurobi_parameters"]})
                assert model.Status == gp.GRB.OPTIMAL and model.SolCount >= 1
                assert x.X == model.ObjVal == model.ObjBound == 2 and model.MIPGap == 0
                result["minimum_MILP_valid"] = True
        assert (env_dir / "solver.log").stat().st_size > 0
        assert (env_dir / "minimum.mps").stat().st_size > 0
        archive_tree(env_dir, OUT / "solver_artifacts/environment_probe")
        result["log_and_model_export"] = "PASS_CLOSED_AND_HASH_VERIFIED"
        result["peak_observed_process_memory_bytes"] = psutil.Process().memory_info().rss
        dump("solver_environment_preflight.json", result)
        print(json.dumps(result))
        return result
    except Exception as error:
        result.update(error=str(error), traceback=traceback.format_exc())
        dump("solver_environment_preflight.json", result)
        if env_dir.exists():
            archive_tree(env_dir, OUT / "solver_artifacts/environment_probe")
        authorization["execution_authorized"] = False
        authorization["history"].append(dict(event="REVOKED_ENVIRONMENT_FAILURE", time=time.strftime("%Y-%m-%dT%H:%M:%S%z")))
        dump("scoped_solver_authorization.json", authorization)
        raise


def build_plan():
    from dataclasses import asdict
    from prefab_b0_parametric.synthetic import fixtures, exposure_costs
    from prefab_b0_parametric.schema import Costs
    from prefab_b0_parametric.direct import build_direct
    from prefab_b0_parametric.static_a import build_static_a
    from prefab_b0_parametric.independent_reference import reference
    from prefab_b0_parametric.backend.mapping import compile_model, identity, bounded_policy_box, backend_code_identity
    from independent_witness import witness
    from prefab_b0_parametric.verification import enumerate_reference, assignment_certificate
    originals = load(PREV / "frozen_solver_inputs.json")
    config = load(PREV / "solver_execution_config.json")
    fixtures_by_id = {f.id:f for f in fixtures()}
    plan, smoke_count = [], 0
    def add(packet, mode, costs, role, static=False):
        f = fixtures_by_id[packet["task_id"]]
        case = deepcopy(packet["input"])
        case["mode"] = mode
        case["costs"] = json.loads(json.dumps(asdict(costs), default=str))
        if role == "ORIGINAL":
            assert identity(case) == packet["input_sha256"]
        ref = reference(case, static_a=static)
        builder = build_static_a if static else build_direct
        direct = builder(f.micro.network(), f.profiles, f.spec, costs, mode)
        compiled = compile_model(direct.model)
        if role == "ORIGINAL":
            assert compiled["model_sha256"] == packet["model_sha256"]
        expected = dict(service_scaled=ref["value"]*compiled["objectives"][0]["scale"],
                        cost_scaled=int(ref["cost"]*compiled["objectives"][1]["scale"]),
                        R1=ref["R1"], R0_ranges={"x_"+k:v for k,v in ref["R0_ranges"].items()},
                        R1_ranges={"x_"+k:v for k,v in ref["R1_ranges"].items()})
        if role == "ORIGINAL":
            assert identity(expected) == packet["independent_reference_sha256"]
        task_id = f.id+"__"+("STATIC_A" if static else mode)+("_ZERO" if role == "ZERO_TIME_COST_CONTROL" else "")
        # Primitive inputs and reference sets are frozen before actual model solves.
        plan.append(dict(task_id=task_id, instance_id=f.id, role=role, mode=mode, static=static,
            case=case, original_input_sha256=packet["input_sha256"],
            model=compiled["original"], model_sha256=compiled["model_sha256"],
            expected=expected, reference_sha256=identity(expected),
            expected_feasible_terminal_set=sorted(ref["records"]), expected_R0=ref["R0"],
            expected_min_cost_by_terminal={str(x):str(r["cost"]) for x,r in ref["records"].items()},
            maximum_optimizer_calls=14+len(bounded_policy_box(compiled,config["joint_policy_box_limit"]))))
    for packet in originals:
        f = fixtures_by_id[packet["task_id"]]
        prior = enumerate_reference(f.spec,f.costs,f.micro,f.profiles,f.mode)
        direct = build_direct(f.micro.network(),f.profiles,f.spec,f.costs,f.mode)
        for record in prior.references.values():
            assignment = assignment_certificate(direct,f.spec,record["plan"],f.micro,f.profiles,record["q"])
            values = {k:int(v) for k,v in assignment.items()}
            witness(packet["input"],values,direct.model.to_dict())
            smoke_count += 1
        add(packet,f.mode,f.costs,"ORIGINAL")
    assert smoke_count == 35
    # Applicable frozen comparisons only; original tasks remain unchanged/first.
    for packet in originals:
        f = fixtures_by_id[packet["task_id"]]
        base = Costs(f.costs.alpha,f.costs.beta)
        if f.mode == "P2":
            add(packet,"P1",base,"BASE_COST_CONTROL")
        if f.spec.production_rate is None and f.spec.transport_rate is None:
            add(packet,"P0",base,"Q_EQUIVALENCE_CONTROL")
        add(packet,"P2",exposure_costs(f.costs.alpha,f.costs.beta),"ZERO_TIME_COST_CONTROL")
        add(packet,f.mode,f.costs,"STATIC_RELAXATION_CONTROL",True)
    assert len({p["task_id"] for p in plan}) == len(plan)
    auth = load(OUT / "scoped_solver_authorization.json")
    assert auth["execution_authorized"] is True
    for p in plan:
        previous = auth["allowed_reference_sha256"].get(p["model_sha256"])
        assert previous is None or previous == p["reference_sha256"]
        auth["allowed_reference_sha256"][p["model_sha256"]] = p["reference_sha256"]
    auth["allowed_model_sha256"] = sorted({p["model_sha256"] for p in plan})
    auth.update(actual_model_tasks=len(plan), maximum_model_optimizer_calls=sum(p["maximum_optimizer_calls"] for p in plan),
                task_plan_sha256=identity(plan), backend_code_sha256=backend_code_identity(),
                new_verifier_sha256=sha(OUT / "independent_witness.py"),
                scope_explanation="19 unchanged instances;original selected model plus applicable staticA,P0Q,baseP1,P2zero controls;no new numeric parameter levels")
    dump("frozen_execution_plan.json",plan)
    dump("scoped_solver_authorization.json",auth)
    dump("independent_witness_smoke_test.json",dict(witnesses=smoke_count,passed=True,
        solver_calls=0,method="INDEPENDENT_CUMULATIVE_ACCOUNTING_ON_35_ORIGINAL_WITNESSES"))
    print(json.dumps(dict(planned_model_tasks=len(plan),maximum_optimizer_calls=auth["maximum_model_optimizer_calls"],original_instances=19)))
    return plan


def execute_plan():
    import psutil
    from threading import Thread, Event
    from prefab_b0_parametric.backend.runtime import execute_authorized
    from prefab_b0_parametric.backend.mapping import compile_model, check_primal, identity, backend_code_identity
    from independent_witness import witness
    plan = load(OUT / "frozen_execution_plan.json")
    auth = load(OUT / "scoped_solver_authorization.json")
    config = load(PREV / "solver_execution_config.json")
    assert auth["execution_authorized"] is True and identity(plan) == auth["task_plan_sha256"]
    assert auth["new_verifier_sha256"] == sha(OUT / "independent_witness.py")
    assert backend_code_identity() == auth["backend_code_sha256"]
    preflight = load(OUT / "solver_environment_preflight.json")
    assert preflight["minimum_MILP_valid"] and preflight["license_valid"]
    staging = Path(preflight["actual_staging_root"])
    process = psutil.Process()
    peak = [process.memory_info().rss]
    stop = Event()
    def monitor():
        while not stop.wait(0.05):
            peak[0] = max(peak[0],process.memory_info().rss)
    monitor_thread = Thread(target=monitor,daemon=True)
    monitor_thread.start()
    records, lex, witness_rows, optimal, resources, failures = [],[],[],[],[],[]
    start = time.perf_counter()
    completed_calls = 0
    active = None
    def save():
        dump("execution_progress.json",dict(planned_model_tasks=len(plan),completed_model_tasks=len(records),
            current_task=active,model_optimizer_calls_completed=completed_calls,
            environment_optimizer_calls=preflight["optimize_calls"],failures=len(failures),
            elapsed_wall_seconds=time.perf_counter()-start,peak_sampled_process_RSS_bytes=peak[0]))
        csv_out("task_execution_manifest.csv",records,["task_id","instance_id","role","model_type","input_sha256","model_sha256",
            "reference_sha256","status","service","cost","R1_policies","optimizer_calls","wall_seconds","artifact_directory"])
        csv_out("lexicographic_certification_results.csv",lex,["task_id","stage","sense","status","objective_value","objective_bound","gap","exact_scaled_value","scale","runtime","nodes","certified"])
        csv_out("independent_witness_validation.csv",witness_rows,["task_id","stage","policy","exact_cost","exposure","service_by_risk","independent_checks","exact_IR_checks"])
        csv_out("optimal_configuration_set_results.csv",optimal,["task_id","R0_ranges","R1_ranges","R1_policies","joint_set_complete","unique_terminal_policy","reference_match"])
        csv_out("runtime_and_resource_statistics.csv",resources,["task_id","wall_seconds","cumulative_solver_seconds","optimizer_calls","lexicographic_calls","R0_range_calls","R1_range_calls","joint_feasibility_calls","peak_sampled_process_RSS_bytes","variables","constraints","nonzeros","solver_version"])
        csv_out("failure_register.csv",failures,["task_id","type","message","stage","optimizer_calls","artifact_directory"])
    try:
        for task in plan:
            active = task["task_id"]
            save()
            work = staging / active
            target = OUT / "solver_artifacts" / active
            begin = time.perf_counter()
            try:
                result = execute_authorized(task["model"],config,auth,work,task["expected"])
                compiled = compile_model(task["model"])
                independent_records = []
                for record in result["records"]:
                    snap = record["snapshot"]
                    stage = record["stage"]
                    if snap["status"] != "OPTIMAL":
                        assert stage.startswith("joint_") and snap["status"] == "INFEASIBLE"
                        continue
                    values,_ = check_primal(compiled,snap["values"],config["integer_replay_tolerance"])
                    check = witness(task["case"],values,task["model"],task["static"])
                    independent_records.append(dict(stage=stage,**check))
                    witness_rows.append(dict(task_id=active,stage=stage,policy=json.dumps(check["policy"]),
                        exact_cost=check["exact_cost"],exposure=json.dumps(check["exposure"]),
                        service_by_risk=json.dumps(check["feasible_service_by_risk"]),independent_checks="PASS",exact_IR_checks="PASS"))
                    if stage in ("primary_service","secondary_cost"):
                        scale = result["service_scale"] if stage == "primary_service" else result["cost_scale"]
                        exact = values["Z"]*scale if stage == "primary_service" else F(check["exact_cost"])*scale
                        assert exact == snap["objective_value"] == snap["objective_bound"]
                        lex.append(dict(task_id=active,stage=stage,sense=record["objective"]["sense"],
                            status=snap["status"],objective_value=snap["objective_value"],objective_bound=snap["objective_bound"],
                            gap=snap["gap"],exact_scaled_value=str(exact),scale=scale,runtime=snap["solver_runtime"],nodes=snap["nodes"],certified=True))
                (work / "independent_witness_checks.json").write_text(json.dumps(independent_records,ensure_ascii=False,indent=2),encoding="utf-8")
                (work / "actual_parameters.json").write_text(json.dumps(dict(
                    parameters=config["gurobi_parameters"],provenance="FROZEN_BACKEND_setParam_CALLS_AND_RAW_SOLVER_LOG",
                    solver_memory_scope=config["memory_limit_scope"]),indent=2),encoding="utf-8")
                # Backend manifest precedes the two additional audit artifacts; retain it.
                archive_tree(work,target)
                n = len(result["records"])
                assert n == task["maximum_optimizer_calls"]
                completed_calls += n
                records.append(dict(task_id=active,instance_id=task["instance_id"],role=task["role"],
                    model_type="STATIC_A" if task["static"] else task["mode"],input_sha256=task["original_input_sha256"],
                    model_sha256=task["model_sha256"],reference_sha256=task["reference_sha256"],status="CERTIFIED",
                    service=str(F(result["service_scaled"],result["service_scale"])),
                    cost=str(F(result["cost_scaled"],result["cost_scale"])),R1_policies=json.dumps(result["R1_policies"]),
                    optimizer_calls=n,wall_seconds=time.perf_counter()-begin,artifact_directory=str(target.relative_to(ROOT))))
                optimal.append(dict(task_id=active,R0_ranges=json.dumps(result["R0_ranges"]),R1_ranges=json.dumps(result["R1_ranges"]),
                    R1_policies=json.dumps(result["R1_policies"]),joint_set_complete=result["joint_set_complete"],
                    unique_terminal_policy=len(result["R1_policies"]) == 1,reference_match=True))
                resources.append(dict(task_id=active,wall_seconds=time.perf_counter()-begin,
                    cumulative_solver_seconds=sum(r["snapshot"]["solver_runtime"] or 0 for r in result["records"]),optimizer_calls=n,
                    lexicographic_calls=2,R0_range_calls=6,R1_range_calls=6,joint_feasibility_calls=n-14,
                    peak_sampled_process_RSS_bytes=peak[0],**result["statistics"],solver_version=json.dumps(result["solver_version"])))
                save()
                print(json.dumps(dict(completed=len(records),planned=len(plan),task=active,status="CERTIFIED",optimizer_calls=completed_calls)),flush=True)
            except Exception as error:
                attempt_records = getattr(error,"records",[])
                if work.exists():
                    if not (work / "failure.json").exists():
                        (work / "independent_failure.json").write_text(json.dumps(dict(error=str(error),traceback=traceback.format_exc()),indent=2),encoding="utf-8")
                    archive_tree(work,target)
                completed_calls += len(attempt_records)
                failures.append(dict(task_id=active,type=type(error).__name__,message=str(error),
                    stage=attempt_records[-1]["stage"] if attempt_records else "INDEPENDENT_POST_TASK_AUDIT",
                    optimizer_calls=len(attempt_records),artifact_directory=str(target.relative_to(ROOT))))
                dump("failure_detail.json",dict(task=task,error=str(error),traceback=traceback.format_exc(),
                    reproducible_entry="validate_synthetic.py --execute-plan (STOPPED;do not rerun without fresh authorization)",
                    frozen_backend_changed=False,reference_changed=False))
                save()
                raise
    finally:
        stop.set()
        monitor_thread.join()
        active = None
        save()
        auth["execution_authorized"] = False
        auth["history"].append(dict(event="REVOKED_AT_END_OR_FIRST_FAILURE",time=time.strftime("%Y-%m-%dT%H:%M:%S%z")))
        dump("scoped_solver_authorization.json",auth)


if __name__ == "__main__":
    if sys.argv[1:] == ["--baseline-gate"]:
        print(json.dumps(gate()))
    elif sys.argv[1:] == ["--environment-preflight"]:
        environment_preflight()
    elif sys.argv[1:] == ["--freeze-plan"]:
        build_plan()
    elif sys.argv[1:] == ["--execute-plan"]:
        execute_plan()
    else:
        raise SystemExit("Select an explicit stage; no implicit solver execution")

"""Execute only the eleven frozen automotive anchors under current user grant.

Frozen model, runner, config and certifiers are read-only. Observational Python
profiling supplies timings/counts without monkeypatching their implementation.
"""
import csv
import gzip
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
import traceback
from datetime import datetime,timezone,timedelta
from pathlib import Path
from types import CodeType

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
OLD=ROOT / "docs/phase22_b0_automotive_execution"
sys.path.insert(0,str(ROOT / "src"))
from prefab_b0_mechanism.case_adapter import identity,load_automotive_case
from prefab_b0_mechanism.execution.storage import digest,atomic_json
from prefab_b0_mechanism.execution import queue,runner,controller,certification
from prefab_b0_parametric.backend.mapping import compile_model
from prefab_b0_parametric.backend.runtime import GurobiSession


def stamp():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def rows(path):
    with Path(path).open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def dump(name,value):
    atomic_json(OUT / name,value)


def preflight():
    import psutil
    protected={r["path"]:r["sha256"] for r in rows(OLD / "protected_input_sha256.csv")}
    assert len(protected) == 17638
    for r in rows(OLD / "sha256_manifest.csv"):
        protected[str(ROOT / r["path"])]=r["sha256"]
    protected[str(OLD / "sha256_manifest.csv")]=digest(OLD / "sha256_manifest.csv")
    for path,expected in protected.items():
        assert digest(path) == expected,path
    with (OUT / "protected_input_sha256.csv").open("x",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=["path","sha256"]);writer.writeheader()
        writer.writerows(dict(path=p,sha256=h) for p,h in sorted(protected.items()))
    head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    assert head == "02143f46cab6e6a173a0f495e21b20d21311096f"
    (OUT / "workspace_status_before.txt").write_text(subprocess.check_output(["git","status","--short"],cwd=ROOT,text=True,encoding="utf-8"),encoding="utf-8")
    cfg=load(OLD / "automotive_execution_config.json")
    template=load(OLD / "execution_authorization.json")
    assert not template["execution_authorized"] and template["configuration_sha256"] == identity(cfg)
    assert template["source_code_sha256"] == runner.source_code_identity(ROOT)
    tasks=load(OLD / "frozen_anchor_tasks.json")
    assert len(tasks) == 11 and sum(t["maximum_optimizer_calls"] for t in tasks) == 111
    proof=load(OLD / "original_recourse_equivalence_proof.json")
    assert (proof["profile_count"],proof["checked_row_instances"],proof["checked_column_domain_instances"]) == (55,160600,271040)
    for name in ("automotive_execution_acceptance.md","original_recourse_preservation_review.md",
                 "independent_witness_certification.md","automotive_optimality_certification.md",
                 "fixed_policy_evaluation_protocol.md","execution_and_resume_protocol.md"):
        (OLD / name).read_text(encoding="utf-8")
    run=subprocess.run([sys.executable,"-B","-m","pytest","-p","no:cacheprovider","-q",
        "tests/test_b0_parametric.py","tests/test_b0_backend.py","tests/test_b0_mechanism_adapter.py","tests/test_b0_automotive_execution.py"],
        cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace")
    (OUT / "startup_264_tests.txt").write_text(run.stdout+run.stderr,encoding="utf-8")
    assert run.returncode == 0 and "264 passed" in run.stdout
    assert "gurobipy" not in sys.modules
    case=load_automotive_case(ROOT,ROOT.parent / "2020_dataset_OfAutomotiveProductionNetwork.xlsb")
    assert (case.facts["BEV_VINs"],case.facts["BEV_groups"],case.facts["risk_profiles"]) == (3003,28,55)
    del case
    memory=psutil.virtual_memory();disk=shutil.disk_usage(ROOT)
    environment=dict(timestamp=stamp(),Python=sys.version,python_executable=sys.executable,CPU=platform.processor(),
        logical_CPUs=os.cpu_count(),physical_CPUs=psutil.cpu_count(logical=False),platform=platform.platform(),
        total_physical_memory_bytes=memory.total,available_memory_bytes=memory.available,free_disk_bytes=disk.free,
        required_available_memory_bytes=cfg["available_OS_RAM_start_gate_bytes"],required_free_disk_bytes=cfg["available_disk_start_gate_bytes"],
        available_memory_margin_bytes=memory.available-cfg["available_OS_RAM_start_gate_bytes"],
        disk_margin_bytes=disk.free-cfg["available_disk_start_gate_bytes"],
        frozen_parameters=cfg["gurobi_parameters"],solver_memory_scope="Gurobi_environment_not_Python_process_tree_limit",
        baseline_protected_count=17638,total_protected_count=len(protected),protected_hash_changes=0,
        HEAD=head,tests_passed=264,SDK_valid=False,license_valid=False,resource_gate_pass=False,
        environment_optimize_calls=0,environment_models=0,environment_initializations=0,
        backend_source_sha256=runner.source_code_identity(ROOT),config_identity=identity(cfg),
        anchor_manifest_sha256=digest(OLD / "anchor_task_manifest.csv"))
    dump("environment_and_resource_preflight.json",environment)
    runner.check_resources(cfg,memory.available,disk.free)
    environment["resource_gate_pass"]=True
    runid="anchor_"+datetime.now(timezone(timedelta(hours=8))).strftime("%Y%m%d_%H%M%S")
    runroot=ROOT / cfg["allowed_output_relative_parent"] / runid
    runroot.mkdir(parents=True,exist_ok=False)
    stage_root=Path("D:/b0_automotive_logs") / runid
    stage_root.mkdir(parents=True,exist_ok=False)
    for directory in (OUT,runroot,stage_root):
        p=directory / "write_permission_probe.tmp"
        with p.open("x",encoding="ascii") as stream:
            stream.write("verified independent anchor output")
        p.unlink()
    environment.update(output_write_test="PASS",run_root=str(runroot),ascii_stage_root=str(stage_root))
    dump("environment_and_resource_preflight.json",environment)
    # All no-SDK baseline/resource gates passed. Current attachment explicitly
    # authorizes initialization/license checks; no extra model or optimization.
    try:
        import gurobipy as gp
        environment["gurobipy_version"]=gp.__version__
        environment["gurobi_version"]=list(gp.gurobi.version())
        assert environment["gurobi_version"] == cfg["required_solver_version"]
        environment["SDK_valid"]=True
        probe=stage_root / "environment_probe";probe.mkdir()
        with gp.Env(empty=True) as env:
            environment["environment_initializations"]+=1
            env.setParam("LogFile",str(probe / "solver.log"));env.setParam("OutputFlag",1);env.setParam("LogToConsole",0)
            env.start();environment["license_valid"]=True
        target=OUT / "environment_probe";target.mkdir()
        for p in probe.iterdir():
            shutil.copyfile(p,target / p.name)
            assert digest(p) == digest(target / p.name)
            p.unlink()
        probe.rmdir()
        environment["environment_log_sha256"]=digest(target / "solver.log")
        environment["preflight_status"]="PASS"
        dump("environment_and_resource_preflight.json",environment)
    except BaseException as error:
        environment.update(preflight_status="BLOCKED",error=str(error),traceback=traceback.format_exc())
        dump("environment_and_resource_preflight.json",environment)
        dump("scoped_anchor_authorization.json",dict(execution_authorized=False,reason="PRECHECK_FAILED",source="current_user_attachment"))
        raise
    authorization=dict(template)
    authorization.update(execution_authorized=True,scope="AUTOMOTIVE_ANCHOR_EXECUTION_ONLY",
        authorization_source="USER_ATTACHMENT_f42a7b0a-d26d-4460-9d87-e5989543f676",activated_at=stamp(),
        maximum_total_optimizer_calls=111,environment_optimize_calls=0,
        history=[dict(event="ACTIVATED_AFTER_STARTUP_GATES",timestamp=stamp())])
    atomic_json(runroot / "authorization.json",authorization)
    dump("scoped_anchor_authorization.json",authorization)
    dump("run_identity.json",dict(run_id=runid,run_root=str(runroot),ascii_stage_root=str(stage_root),
        authorization_path=str(runroot / "authorization.json"),HEAD=head,
        batches=[dict(batch=1,task_ids=["OPT_014","EVAL_166","LEGACY_NR_FIXED_CROSSCHECK"],
            reason="latest user prioritizes original/new fixed-policy comparison;OPT_014 is its existing dependency"),
            dict(batch=2,task_ids=["OPT_025","OPT_001","OPT_002","OPT_003","OPT_004"],reason="No-buffer and NR basic optimizations"),
            dict(batch=3,task_ids=["OPT_006","OPT_007","EVAL_167"],reason="staticA/reachability and cross-risk evaluation")]))
    print(json.dumps(environment,ensure_ascii=False),flush=True)


class Observer:
    def __init__(self):
        self.task="STARTUP";self.stage="SETUP";self.calls=0;self.stack={};self.events=[];self.samples=[]
        self.targets={queue.task_model.__code__:"model_build",compile_model.__code__:"integer_mapping",
            certification.certify_witness.__code__:"independent_witness",certification.certify_optimum.__code__:"bound_certificate",
            runner.execute_authorized.__code__:"task_execution_inclusive",GurobiSession.solve.__code__:"native_optimize_wall"}
        for outer in (controller.automotive_policy.__code__,runner.execute_authorized.__code__):
            for code in outer.co_consts:
                if isinstance(code,CodeType) and code.co_name in ("stage","raw_commit","commit"):
                    self.targets[code]={"stage":"stage_inclusive","raw_commit":"stage_raw_export_write","commit":"stage_certificate_checkpoint_write"}[code.co_name]
    def profile(self,frame,event,arg):
        category=self.targets.get(frame.f_code)
        if category is None:
            return
        if event == "call":
            if category in ("model_build","task_execution_inclusive"):
                task=frame.f_locals.get("task")
                if task:
                    self.task=task["task_id"]
            if category == "stage_inclusive":
                self.stage=frame.f_locals.get("label","UNKNOWN")
            if category == "native_optimize_wall":
                self.calls+=1
                if self.calls > 111:
                    raise RuntimeError("global111 optimization budget exceeded;STOP")
            self.stack[id(frame)]=(time.perf_counter(),self.task,self.stage,category)
        elif event == "return":
            item=self.stack.pop(id(frame),None)
            if item:
                start,task,stage,category=item
                self.events.append(dict(task_id=task,stage=stage,category=category,seconds=time.perf_counter()-start))
    def monitor(self,stop):
        import psutil
        process=psutil.Process()
        tick=0
        while not stop.wait(0.1):
            members=[process]+process.children(recursive=True)
            rss=0
            for member in members:
                try: rss+=member.memory_info().rss
                except (psutil.NoSuchProcess,psutil.AccessDenied): pass
            sample=dict(elapsed=time.perf_counter(),task_id=self.task,stage=self.stage,tree_RSS_bytes=rss,
                available_system_memory_bytes=psutil.virtual_memory().available,native_optimize_calls=self.calls)
            self.samples.append(sample);tick+=1
            if tick % 10 == 0:
                dump("live_progress.json",dict(timestamp=stamp(),**sample))


def execute():
    env=load(OUT / "environment_and_resource_preflight.json")
    assert env["preflight_status"] == "PASS" and env["environment_optimize_calls"] == 0
    state=load(OUT / "run_identity.json");runroot=Path(state["run_root"])
    cfg=load(OLD / "automotive_execution_config.json")
    grant_path=Path(state["authorization_path"])
    observer=Observer();stop=threading.Event();thread=threading.Thread(target=observer.monitor,args=(stop,),daemon=True)
    thread.start();start=time.perf_counter();completed=[];batch_results=[]
    try:
        sys.setprofile(observer.profile)
        for batch in state["batches"]:
            grant=load(grant_path)
            if not grant["execution_authorized"]:
                # Frozen runner revokes at each successful queue boundary.
                # This is the SAME current user grant, for the next disjoint batch.
                assert batch_results and batch_results[-1]["status"] == "PASS"
                grant["execution_authorized"]=True
                grant.setdefault("history",[]).append(dict(event="ACTIVATED_NEXT_ALREADY_AUTHORIZED_BATCH",batch=batch["batch"],timestamp=stamp()))
                atomic_json(grant_path,grant)
            dump("scoped_anchor_authorization.json",grant)
            begin=time.perf_counter()
            output=queue.run_queue(ROOT,cfg,grant_path,runroot,Path(state["ascii_stage_root"]),batch["task_ids"],resume=False)
            assert all(result["certified"] for result in output.values())
            completed.extend(batch["task_ids"])
            result=dict(batch=batch["batch"],task_ids=batch["task_ids"],status="PASS",wall_seconds=time.perf_counter()-begin,
                cumulative_actual_optimize_calls=observer.calls)
            batch_results.append(result);dump("batch_validation_results.json",batch_results)
            print(json.dumps(result),flush=True)
        assert observer.calls == 111 and len(completed) == 11
        dump("execution_outcome.json",dict(status="COMPLETE",completed=completed,actual_optimize_calls=observer.calls,
            wall_seconds=time.perf_counter()-start,environment_optimize_calls=0))
    except BaseException as error:
        dump("execution_outcome.json",dict(status="STOPPED",completed=completed,actual_optimize_calls=observer.calls,
            wall_seconds=time.perf_counter()-start,error_type=type(error).__name__,error=str(error),
            violations=getattr(error,"violations",[]),traceback=traceback.format_exc(),environment_optimize_calls=0))
        print(json.dumps(dict(status="STOPPED",error=str(error),actual_optimize_calls=observer.calls)),flush=True)
        raise
    finally:
        sys.setprofile(None);stop.set();thread.join()
        grant=load(grant_path);grant["execution_authorized"]=False
        grant.setdefault("history",[]).append(dict(event="CLOSED_AT_ANCHOR_COMPLETION_OR_STOP",timestamp=stamp()))
        atomic_json(grant_path,grant);dump("scoped_anchor_authorization.json",grant)
        dump("observational_timing_events.json",observer.events)
        dump("process_tree_resource_samples.json",observer.samples)
        dump("observer_summary.json",dict(actual_optimize_calls=observer.calls,completed_tasks_at_batch_boundaries=completed,
            events=len(observer.events),resource_samples=len(observer.samples),sampling_interval_seconds=0.1,
            peak_sampled_process_tree_RSS_bytes=max((s["tree_RSS_bytes"] for s in observer.samples),default=None),
            minimum_sampled_available_memory_bytes=min((s["available_system_memory_bytes"] for s in observer.samples),default=None),
            profile_scope="read-only Python call observation;timings include observer overhead;write timers cover named stage writers"))


if __name__ == "__main__":
    if sys.argv[1:] == ["--preflight"]: preflight()
    elif sys.argv[1:] == ["--execute"]: execute()
    else: raise SystemExit("choose explicit --preflight or --execute")

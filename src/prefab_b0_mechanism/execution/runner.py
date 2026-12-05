"""One-worker automotive runner. No SDK operation before explicit hard gates."""
import gzip
import importlib
import json
import os
import shutil
import threading
import uuid
from pathlib import Path

from prefab_b0_parametric.backend.mapping import compile_model,identity
from prefab_b0_parametric.backend.runtime import GurobiSession
from .controller import automotive_policy,candidate_face,probe_joint_face
from .storage import CheckpointStore,atomic_json,digest

_TOKEN=object()


class ScopedSession(GurobiSession):
    """Reuse shared SDK translation/snapshot API, with automotive authorization."""
    def __init__(self,sdk,model,token=None):
        if getattr(sdk,"__name__",None) == "gurobipy" and token is not _TOKEN:
            raise PermissionError("real automotive session needs authorized factory")
        self.sdk,self.model,self.columns,self.constraints=sdk,model,{},{}


def source_code_identity(root):
    root=Path(root)
    files=sorted((root / "src/prefab_b0_parametric").rglob("*.py"))+sorted((root / "src/prefab_b0_mechanism").rglob("*.py"))
    entry=root / "scripts/run_b0_automotive_anchors.py"
    if entry.exists():
        files.append(entry)
    return identity({p.relative_to(root).as_posix():digest(p) for p in files})


def check_resources(config,available_memory,free_disk):
    if available_memory < config["available_OS_RAM_start_gate_bytes"] or free_disk < config["available_disk_start_gate_bytes"]:
        raise RuntimeError("frozen OS startup resource gate failed;do not change limits")


def _safe(value):
    if isinstance(value,float) and (value != value or value in (float("inf"),-float("inf"))):
        return str(value)
    if isinstance(value,dict):
        return {k:_safe(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):
        return [_safe(v) for v in value]
    return value


def execute_authorized(model,context,task,config,authorization,output_root,ascii_stage_root,repository_root,*,parent_result=None):
    # Intentionally before model compilation, directories, memory probes or SDK import.
    if authorization.get("execution_authorized") is not True:
        raise PermissionError("SOLVER_EXECUTION_AUTHORIZED=FALSE")
    if task["task_id"] not in config["anchor_order"]:
        raise PermissionError("this configuration permits only frozen anchors")
    if authorization.get("configuration_sha256") != identity(config):
        raise PermissionError("configuration identity outside authorization")
    if authorization.get("task_sha256",{}).get(task["task_id"]) != identity(task):
        raise PermissionError("task identity outside authorization")
    if authorization.get("source_code_sha256") != source_code_identity(repository_root):
        raise PermissionError("backend source identity changed")
    if authorization.get("network_identity") != context["network_identity"] or authorization.get("risk_catalog_sha256") != context["risk_catalog_sha256"]:
        raise PermissionError("automotive instance/risk identity changed")
    base_context={k:v for k,v in context.items() if k not in ("fixed_source_sha256","fixed_policy","fixed_preparation_exposure")}
    if config["context_sha256_by_task"].get(task["task_id"]) != identity(base_context):
        raise PermissionError("task preparation,network or risk vectors differ from frozen context")
    compiled=compile_model(model)
    task_identity=identity(dict(task=task,model=compiled["model_sha256"],context=context,config=config,code=authorization["source_code_sha256"]))
    output_root=Path(output_root)
    store=CheckpointStore(output_root / (task["task_id"]+".checkpoint.json"),task_identity)
    prior=store.load()
    if prior and prior["status"] == "CERTIFIED":
        return json.loads(Path(prior["result_file"]).read_text(encoding="utf-8"))
    if prior and prior["status"] not in ("RUNNING","INTERRUPTED_RESUMABLE"):
        raise RuntimeError("uncertified failure requires independent review;no automatic retry")
    import psutil
    output_root.mkdir(parents=True,exist_ok=True)
    stage_root=Path(ascii_stage_root)
    if not stage_root.is_absolute() or not str(stage_root).isascii():
        raise ValueError("ASCII absolute staging directory required")
    check_resources(config,psutil.virtual_memory().available,shutil.disk_usage(output_root).free)
    attempt=uuid.uuid4().hex
    archive=output_root / "attempts" / (task["task_id"]+"_"+attempt)
    archive.mkdir(parents=True,exist_ok=False)
    stage=stage_root / (task["task_id"]+"_"+attempt);stage.mkdir(parents=True,exist_ok=False)
    lock=output_root / "worker.lock"
    try:
        with lock.open("x",encoding="ascii") as stream:
            stream.write(str(os.getpid())+" "+attempt)
    except FileExistsError:
        raise RuntimeError("single-worker lock exists;verify owner before recovery")
    payload=prior or dict(task_identity=task_identity,status="RUNNING",phase="READY_NEXT_STAGE",records=[],artifact_sha256={},native_optimize_invocations=0)
    payload.update(model_sha256=compiled["model_sha256"],context_sha256=identity(context),configuration_sha256=identity(config),
                   source_code_sha256=authorization["source_code_sha256"],task_specification_sha256=identity(task))
    payload.update(current_attempt=attempt,archive_directory=str(archive),phase="READY_NEXT_STAGE")
    saved=[]
    for entry in payload["records"]:
        with gzip.open(entry["raw_file"],"rt",encoding="utf-8") as stream:
            saved.append(json.load(stream))
    peak=[psutil.Process().memory_info().rss];stop=threading.Event()
    def monitor():
        process=psutil.Process()
        while not stop.wait(0.05):
            peak[0]=max(peak[0],process.memory_info().rss)
    th=threading.Thread(target=monitor,daemon=True);th.start()
    result=None
    pending_raw={}
    try:
        inputs={"original_spec.json.gz":compiled["original"],"context.json.gz":context,
            "variable_aliases.json.gz":dict(columns=compiled["aliases"],
                row_mapping="r%06d corresponds to original_spec.rows[index] with positive rational LCM scaling",
                original_statistics=compiled["statistics"])}
        for name,value in inputs.items():
            path=archive / name
            with path.open("xb") as binary,gzip.open(binary,"wt",encoding="utf-8") as stream:
                json.dump(value,stream,ensure_ascii=False,allow_nan=False)
            payload["artifact_sha256"][str(path)]=digest(path)
        sdk=importlib.import_module("gurobipy")
        if list(sdk.gurobi.version()) != config["required_solver_version"]:
            raise RuntimeError("frozen SDK version mismatch")
        with sdk.Env(empty=True) as env:
            env.setParam("LogFile",str(stage / "solver.log"));env.setParam("OutputFlag",1);env.setParam("LogToConsole",0);env.start()
            with sdk.Model("B0_automotive_scoped",env=env) as native:
                for key,value in config["gurobi_parameters"].items():
                    native.setParam(key,value)
                session=ScopedSession(sdk,native,_TOKEN)
                original_solve=session.solve
                def counted_solve():
                    if payload["native_optimize_invocations"] >= task["maximum_optimizer_calls"]:
                        raise RuntimeError("frozen per-task optimization call cap reached")
                    payload["optimization_intents"]=payload.get("optimization_intents",0)+1
                    payload["phase"]="SOLVER_RUNNING";store.write(payload)
                    payload["native_optimize_invocations"]+=1
                    original_solve()
                session.solve=counted_solve
                atomic_json(archive / "model_identity.json",dict(task=task,model_sha256=compiled["model_sha256"],context_sha256=identity(context),
                    solver_version=list(sdk.gurobi.version()),parameters={k:native.getParamInfo(k)[2] for k in config["gurobi_parameters"]}))
                def raw_commit(record):
                    label=record["stage"]
                    path=archive / (label+".raw.json.gz")
                    with path.open("xb") as binary:
                        with gzip.open(binary,"wt",encoding="utf-8") as stream:
                            json.dump(_safe(record),stream,ensure_ascii=False,allow_nan=False)
                    native.write(str(stage / (label+".mps")))
                    dest=archive / (label+".mps.gz")
                    source_file=stage / (label+".mps")
                    with source_file.open("rb") as src,gzip.open(dest,"xb") as dst:
                        shutil.copyfileobj(src,dst)
                    import hashlib
                    decoded=hashlib.sha256()
                    with gzip.open(dest,"rb") as stream:
                        for chunk in iter(lambda:stream.read(1024*1024),b""):
                            decoded.update(chunk)
                    if decoded.hexdigest() != digest(source_file):
                        raise RuntimeError("MPS archive mismatch")
                    export_identity=archive / (label+".mps_identity.json")
                    atomic_json(export_identity,dict(original_mps_sha256=digest(source_file),gzip_sha256=digest(dest)))
                    source_file.unlink()
                    pending_raw[label]=path
                    payload["artifact_sha256"].update({str(path):digest(path),str(dest):digest(dest),str(export_identity):digest(export_identity)})
                def commit(record,records):
                    label=record["stage"]
                    if label not in pending_raw:
                        return  # Saved raw stages are rechecked, never reoptimized/rearchived.
                    cert=archive / (label+".certificate.json")
                    atomic_json(cert,{k:v for k,v in record.items() if k != "snapshot"})
                    payload["artifact_sha256"][str(cert)]=digest(cert)
                    payload["records"].append(dict(stage=label,raw_file=str(pending_raw.pop(label)),certificate_file=str(cert)))
                    payload.update(status="RUNNING",phase="READY_NEXT_STAGE",last_certified_stage=label)
                    store.write(payload)
                if task["kind"] == "JOINT_CONFIGURATION_DIAGNOSTIC":
                    if saved:
                        raise RuntimeError("partial joint diagnostics require reviewed resume;no duplicate probes")
                    if parent_result is None or not parent_result.get("independently_certified"):
                        raise ValueError("certified parent result required")
                    face=candidate_face(parent_result["R1_ranges"],context,parent_result["cost_scaled"],parent_result["cost_scale"])
                    if face["probes_allowed"]:
                        # Native snapshots/MPS are retained for joint probes as well.
                        def joint_commit(record,records):
                            raw_commit(record);commit(record,records)
                        result=probe_joint_face(compiled,session,context,parent_result,face["candidates"],joint_commit,
                            before_solve=lambda label:payload.update(current_stage=label))
                        result["independently_certified"]=True
                    else:
                        result=dict(full_joint_set_known=False,face=face,records=[],independently_certified=True)
                else:
                    result=automotive_policy(compiled,session,context,task,saved_records=saved,commit=commit,raw_commit=raw_commit,
                        before_solve=lambda label:payload.update(current_stage=label))
        # All native handles including solver.log are closed before archiving.
        for file in stage.iterdir():
            dest=archive / file.name;shutil.copyfile(file,dest)
            if digest(dest) != digest(file):
                raise RuntimeError("closed solver log/archive mismatch")
            file.unlink();payload["artifact_sha256"][str(dest)]=digest(dest)
        stage.rmdir()
        result.update(task_id=task["task_id"],task_identity=task_identity,peak_sampled_process_RSS_bytes=peak[0],
            native_optimize_invocations=payload["native_optimize_invocations"],certified=True,
            artifact_directory=str(archive),model_sha256=compiled["model_sha256"],context_sha256=identity(context),
            configuration_sha256=identity(config),source_code_sha256=authorization["source_code_sha256"],task_specification_sha256=identity(task))
        # Dense columns already live in compressed raw stage records; do not
        # duplicate all large scenario vectors inside the summary result.
        result.pop("primary_witness",None);result.pop("cost_witness",None)
        result["records"]=[dict(stage=r["stage"],raw_file=r["raw_file"],certificate_file=r["certificate_file"]) for r in payload["records"]]
        result_path=archive / "result.json";atomic_json(result_path,_safe(result))
        payload["artifact_sha256"][str(result_path)]=digest(result_path)
        payload.update(status="CERTIFIED",phase="COMPLETE",result_file=str(result_path))
        store.write(payload)
        return result
    except BaseException as error:
        resumed=isinstance(error,KeyboardInterrupt) and payload["phase"] == "READY_NEXT_STAGE"
        payload.update(status="INTERRUPTED_RESUMABLE" if resumed else "FAILED_UNCERTIFIED",
            failure=dict(type=type(error).__name__,message=str(error),violations=getattr(error,"violations",[])),
            peak_sampled_process_RSS_bytes=peak[0])
        atomic_json(archive / "failure.json",_safe(payload["failure"]))
        # After Python unwinds the Env/Model context, preserve closed log evidence.
        for file in stage.iterdir():
            dest=archive / file.name
            if not dest.exists():
                shutil.copyfile(file,dest)
            if digest(dest) == digest(file):
                file.unlink();payload["artifact_sha256"][str(dest)]=digest(dest)
        if not list(stage.iterdir()):
            stage.rmdir()
        store.write(payload)
        raise
    finally:
        stop.set();th.join()
        if lock.exists() and lock.read_text(encoding="ascii").endswith(attempt):
            lock.unlink()

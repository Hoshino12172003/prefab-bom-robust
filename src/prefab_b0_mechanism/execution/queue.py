"""Frozen-manifest single-worker dispatch; no implicit granting of authority."""
import copy
import json
import uuid
from collections import OrderedDict
from pathlib import Path
from prefab_b0_mechanism.case_adapter import load_automotive_case,identity
from .storage import atomic_json,digest
from .runner import execute_authorized,source_code_identity,check_resources
from .task_model import task_model


class TemplateCache:
    """One immutable neutral template maximum; never retain a native model."""
    def __init__(self):
        self.items=OrderedDict()

    def get(self,key,builder):
        if key in self.items:
            template,expected=self.items[key]
            if identity(template.to_dict()) != expected:
                raise ValueError("cached neutral model was contaminated")
        else:
            template=builder();expected=identity(template.to_dict())
            self.items.clear();self.items[key]=(template,expected)
        return copy.deepcopy(template)


def frozen_tasks(root):
    path=Path(root) / "docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json"
    return {t["task_id"]:t for t in json.loads(path.read_text(encoding="utf-8"))}


def verify_inputs(root,config):
    import csv
    root=Path(root)
    for relative,expected in config["frozen_file_sha256"].items():
        if digest(root / relative) != expected:
            raise ValueError("frozen manifest/config hash mismatch: "+relative)
    with (root / config["protected_input_register"]).open(encoding="utf-8-sig",newline="") as stream:
        for row in csv.DictReader(stream):
            if digest(row["path"]) != row["sha256"]:
                raise ValueError("protected input changed: "+row["path"])


def run_queue(root,config,authorization_path,output_root,ascii_stage_root,task_ids,*,resume=False,executor=execute_authorized):
    root=Path(root);authorization_path=Path(authorization_path)
    authorization=json.loads(authorization_path.read_text(encoding="utf-8"))
    if authorization.get("execution_authorized") is not True:
        raise PermissionError("authorization FALSE;no SDK operation or output creation")
    allowed=(root / config["allowed_output_relative_parent"]).resolve()
    output_root=Path(output_root).resolve()
    if (authorization_path.resolve().is_relative_to((root / "docs").resolve()) or
            not output_root.is_relative_to(allowed) or not authorization_path.resolve().is_relative_to(output_root)):
        raise PermissionError("use an independent run grant inside the dedicated output namespace")
    try:
        return _dispatch(root,config,authorization,output_root,ascii_stage_root,task_ids,resume,executor)
    except BaseException as error:
        atomic_json(output_root / ("queue_failure_"+uuid.uuid4().hex+".json"),dict(type=type(error).__name__,message=str(error),
            violated_checks=getattr(error,"violations",[]),remaining_queue=list(task_ids)))
        raise
    finally:
        authorization["execution_authorized"]=False
        authorization["closed_reason"]="QUEUE_COMPLETED_OR_STOPPED"
        atomic_json(authorization_path,authorization)
        manifest={p.relative_to(output_root).as_posix():digest(p) for p in sorted(output_root.rglob("*"))
                  if p.is_file() and p.name != "run_sha256_manifest.json"}
        atomic_json(output_root / "run_sha256_manifest.json",manifest)


def _dispatch(root,config,authorization,output_root,ascii_stage_root,task_ids,resume,executor):
    if authorization.get("configuration_sha256") != identity(config) or authorization.get("source_code_sha256") != source_code_identity(root):
        raise PermissionError("execution/configuration identity mismatch")
    verify_inputs(root,config)
    tasks=frozen_tasks(root)
    tasks.update(config["auxiliary_anchor_tasks"])
    if set(task_ids)-set(config["anchor_order"]):
        raise PermissionError("anchor configuration cannot execute full pilot")
    if set(task_ids)-set(authorization.get("task_sha256",{})):
        raise PermissionError("requested queue extends explicit authorization")
    for name in task_ids:
        if authorization["task_sha256"].get(name) != identity(tasks[name]):
            raise PermissionError("queue task identity mismatch")
    case=load_automotive_case(root,root.parent / "2020_dataset_OfAutomotiveProductionNetwork.xlsb")
    outputs={};output_root=Path(output_root);template_cache=TemplateCache()
    def parent_result(source_id):
        if source_id in outputs:
            return outputs[source_id]
        cp=json.loads((output_root / (source_id+".checkpoint.json")).read_text(encoding="utf-8"))
        payload=cp["payload"]
        if cp["sha256"] != identity(payload) or payload["status"] != "CERTIFIED":
            raise ValueError("source checkpoint not certified/valid")
        if (payload.get("task_specification_sha256") != identity(tasks[source_id]) or
                payload.get("configuration_sha256") != identity(config) or
                payload.get("source_code_sha256") != authorization["source_code_sha256"] or
                payload.get("context_sha256") != config["context_sha256_by_task"].get(source_id)):
            raise ValueError("source task/model/data/code context differs from current frozen scope")
        for path,expected in payload["artifact_sha256"].items():
            if digest(path) != expected:
                raise ValueError("source artifact hash mismatch")
        result=json.loads(Path(payload["result_file"]).read_text(encoding="utf-8"))
        if result["task_id"] != source_id or result["task_identity"] != payload["task_identity"]:
            raise ValueError("source result/task checkpoint mismatch")
        return result
    for name in task_ids:
        task=tasks[name]
        import psutil
        import shutil
        check_resources(config,psutil.virtual_memory().available,shutil.disk_usage(output_root).free)
        if (output_root / (name+".checkpoint.json")).exists() and not resume:
            raise ValueError("existing task checkpoint requires explicit --resume")
        source_id=task["first_stage_source"].split("::")[0]
        source=None;source_hash=None;parent=None
        if task["kind"] != "OPTIMIZATION":
            parent=parent_result(source_id)
            if task["kind"] != "JOINT_CONFIGURATION_DIAGNOSTIC":
                source=parent["fixed_preparation_source"];source_hash=parent["fixed_preparation_source_sha256"]
        model,context=task_model(case,task,source=source,source_sha256=source_hash,root=root,template_cache=template_cache)
        result=executor(model,context,task,config,authorization,output_root,ascii_stage_root,root,parent_result=parent)
        if task["kind"] == "LEGACY_FIXED_RECOURSE_CROSSCHECK":
            comparison=parent_result(task["comparison_task_id"])
            if (result["service_scaled"],result["service_scale"]) != (comparison["service_scaled"],comparison["service_scale"]):
                raise ValueError("original-vs-new fixed-policy recourse service mismatch")
        outputs[name]=result
        atomic_json(output_root / "progress.json",dict(completed=list(outputs),planned=list(task_ids),last=name,
            native_optimize_invocations=sum(r["native_optimize_invocations"] for r in outputs.values())))
        del model,context
    return outputs

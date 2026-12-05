"""Atomic, identity-checked checkpoint files; never overwrite old attempts."""
import hashlib
import json
import os
import time
import uuid
from pathlib import Path
from prefab_b0_mechanism.case_adapter import identity

DELAYS=(0.1,0.2,0.4,0.8,1.6,3.2)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def atomic_json(path,value,*,replace=os.replace,sleep=time.sleep,retry_log=None):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.name+"."+uuid.uuid4().hex+".tmp")
    with temp.open("x",encoding="utf-8") as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False)
        stream.flush();os.fsync(stream.fileno())
    for attempt in range(len(DELAYS)+1):
        try:
            replace(temp,path)
            return
        except OSError as error:
            if getattr(error,"winerror",None) not in (5,32,33) or attempt == len(DELAYS):
                raise
            record=dict(target=str(path),temporary=str(temp),attempt=attempt+1,wait_seconds=DELAYS[attempt],error=str(error))
            if retry_log:
                retry_log(record)
            else:
                with path.with_name(path.name+".atomic_retry.jsonl").open("a",encoding="utf-8") as stream:
                    stream.write(json.dumps(record,ensure_ascii=False)+"\n")
            sleep(DELAYS[attempt])


class CheckpointStore:
    def __init__(self,path,task_identity):
        self.path=Path(path);self.task_identity=task_identity

    def load(self):
        if not self.path.exists():
            return None
        envelope=json.loads(self.path.read_text(encoding="utf-8"))
        payload=envelope["payload"]
        if envelope["sha256"] != identity(payload) or payload["task_identity"] != self.task_identity:
            raise ValueError("checkpoint corruption or task identity mismatch")
        for path,expected in payload.get("artifact_sha256",{}).items():
            if digest(path) != expected:
                raise ValueError("checkpoint artifact integrity mismatch: "+path)
        if payload.get("phase") == "SOLVER_RUNNING":
            raise ValueError("interrupted optimization has no committed result;manual review required,not automatic reoptimize")
        return payload

    def write(self,payload):
        if payload.get("task_identity") != self.task_identity:
            raise ValueError("checkpoint write identity mismatch")
        atomic_json(self.path,dict(payload=payload,sha256=identity(payload)))


def verify_fixed_source(source,source_task_id,expected_hash):
    if source.get("certified") is not True or source.get("task_id") != source_task_id:
        raise ValueError("fixed preparation source task not certified")
    if identity(source) != expected_hash:
        raise ValueError("fixed preparation source hash mismatch")
    if source.get("selection") != "SECONDARY_COST_WITNESS_FROZEN_NOT_RESELECTED_FOR_EVALUATION":
        raise ValueError("fixed preparation is outside frozen witness selection protocol")
    return source["preparation_values"]

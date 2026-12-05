"""Gate 1 only: persistent, locked, hash-chained one-use optimization slots."""
from fractions import Fraction as F
import hashlib
import json
import os
from pathlib import Path
import sys
from .execution import certify,code_identity,scaled
from .linear import Expr


class GateStopped(RuntimeError):pass
class LedgerCorrupt(RuntimeError):pass


def identity(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()


def file_hash(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def expression_data(expr):
    return dict(terms={k:str(v) for k,v in expr.terms.items()},constant=str(expr.constant))


def equality_key(expr,value):return identity(dict(expression=expression_data(expr),value=str(F(value))))


class FileLock:
    """OS lock is released on process death; never delete a stale lock file."""
    def __init__(self,path):self.path=Path(path);self.stream=None
    def __enter__(self):
        self.stream=self.path.open('a+b')
        try:
            if self.path.stat().st_size==0:self.stream.write(b'0');self.stream.flush()
            self.stream.seek(0)
            if sys.platform=='win32':
                import msvcrt
                msvcrt.locking(self.stream.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BaseException:
            self.stream.close();self.stream=None;raise GateStopped('another Gate 1 controller owns the OS lock')
        return self
    def __exit__(self,*args):
        if self.stream is not None:
            self.stream.seek(0)
            if sys.platform=='win32':
                import msvcrt
                msvcrt.locking(self.stream.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(),fcntl.LOCK_UN)
            self.stream.close();self.stream=None


def _journal(path):
    records=[];previous='0'*64
    if not path.exists():return records
    for index,line in enumerate(path.read_text(encoding='utf-8').splitlines()):
        try:
            row=json.loads(line);hash_value=row.pop('hash')
            if row['index']!=index or row['previous']!=previous or identity(row)!=hash_value:raise ValueError('chain')
            row['hash']=hash_value;previous=hash_value;records.append(row)
        except (ValueError,KeyError,TypeError) as exc:raise LedgerCorrupt('journal corruption; no truncation or automatic repair') from exc
    return records


def verify_result_archive(folder,expected_calls=None):
    folder=Path(folder).resolve();marker=json.loads((folder/'completion.json').read_text(encoding='utf-8'))
    manifest=folder/'sha256_manifest.json'
    if marker['archive_integrity']!='PASS' or file_hash(manifest)!=marker['manifest_sha256']:
        raise LedgerCorrupt('result archive manifest mismatch')
    hashes=json.loads(manifest.read_text(encoding='utf-8'))
    required={'solver.log','base_feasibility.mps','model_specification.json','execution_identity.json','result.json'}
    if not required<=set(hashes):raise LedgerCorrupt('missing solver/model provenance artifact')
    if expected_calls is not None and len([n for n in hashes if n.startswith('call_') and n.endswith('.mps')])!=expected_calls:
        raise LedgerCorrupt('call MPS count does not match certified task slots')
    for name,digest in hashes.items():
        path=(folder/name).resolve()
        if path.parent!=folder or not path.is_file() or file_hash(path)!=digest:raise LedgerCorrupt('result archive file mismatch')
    if {p.name for p in folder.iterdir() if p.is_file()}!=set(hashes)|{'sha256_manifest.json','completion.json'}:
        raise LedgerCorrupt('unlisted result artifact')
    return marker


def _fold(records,protocol,run_root):
    state=dict(completed=[],charged=[],accepted=[],active_task=None,active_call=None,paused=False,stopped=False,done=False)
    tasks=[t['id'] for t in protocol['tasks']];calls=protocol['calls']
    for row in records:
        kind=row['kind'];p=row['payload']
        if kind=='INIT':
            if row['index']!=0:raise LedgerCorrupt('duplicate INIT')
        elif kind=='TASK_BEGIN':
            if state['active_task'] or state['stopped'] or p['task_id']!=tasks[len(state['completed'])]:raise LedgerCorrupt('task order')
            state['active_task']=p['task_id']
        elif kind=='CALL_RESERVED':
            i=len(state['charged'])
            if state['stopped'] or state['active_call'] or i>=len(calls) or p['call_id']!=calls[i]['id'] or calls[i]['task_id']!=state['active_task']:
                raise LedgerCorrupt('call order/budget')
            state['charged'].append(p['call_id']);state['active_call']=p['call_id']
        elif kind=='CALL_FINISHED':
            if p['call_id']!=state['active_call']:raise LedgerCorrupt('result without reservation')
            artifact=(run_root/p['artifact']).resolve()
            if not artifact.is_relative_to(run_root.resolve()) or not artifact.is_file() or file_hash(artifact)!=p['artifact_sha256']:
                raise LedgerCorrupt('call artifact missing/hash mismatch')
            if p['accepted']:state['accepted'].append(p['call_id'])
            else:state['stopped']=True
            state['active_call']=None
        elif kind=='TASK_COMPLETED':
            task=next(t for t in protocol['tasks'] if t['id']==state['active_task'])
            artifact=(run_root/p['artifact']).resolve()
            if (p['task_id']!=task['id'] or not set(task['call_ids'])<=set(state['accepted'])
                    or not artifact.is_relative_to(run_root.resolve()) or not artifact.is_file()
                    or file_hash(artifact)!=p['artifact_sha256']):raise LedgerCorrupt('uncertified task checkpoint')
            marker=verify_result_archive(artifact.parent,len(task['call_ids']))
            if (file_hash(artifact.parent/'sha256_manifest.json')!=p['archive_manifest_sha256']
                    or file_hash(artifact.parent/'completion.json')!=p['completion_sha256']):raise LedgerCorrupt('checkpoint archive changed')
            state['completed'].append(task['id']);state['active_task']=None
        elif kind=='PAUSE':
            if state['active_task'] or state['active_call']:raise LedgerCorrupt('unsafe pause')
            state['paused']=True
        elif kind=='RESUME':state['paused']=False
        elif kind=='STOP':state['stopped']=True
        elif kind=='GATE_COMPLETE':
            if state['completed']!=tasks or len(state['accepted'])!=len(calls):raise LedgerCorrupt('incomplete gate')
            state['done']=True
        else:raise LedgerCorrupt('unknown journal event')
    return state


class Gate1Controller:
    def __init__(self,root,protocol_path,authorization_path,run_directory,resume=False):
        self.root=Path(root).resolve();self.protocol_path=Path(protocol_path).resolve();self.auth_path=Path(authorization_path).resolve()
        self.run_root=Path(run_directory).resolve();self.protocol=json.loads(self.protocol_path.read_text(encoding='utf-8'))
        p=self.protocol
        if p['stage']!='GATE_1' or p['max_optimize_calls']!=44 or len(p['tasks'])!=12 or len(p['calls'])!=44:
            raise GateStopped('Gate 1 scope must remain12 tasks/44 calls')
        if len({t['id'] for t in p['tasks']})!=12 or len({c['id'] for c in p['calls']})!=44:raise GateStopped('duplicate planned identity')
        self.auth=self._authorization();self.resume=resume;self.lock=None;self.records=[];self.state=None;self.corrupt=False
        self.verify_inputs()

    def _authorization(self):
        if not self.auth_path.is_file():raise PermissionError('missing independent Gate 1 authorization')
        a=json.loads(self.auth_path.read_text(encoding='utf-8'));p=self.protocol
        if (a.get('execution_authorized') is not True or a.get('stage')!='GATE_1'
                or a.get('protocol_sha256')!=file_hash(self.protocol_path) or a.get('code_sha256')!=code_identity()
                or p['code_sha256']!=code_identity() or a.get('max_optimize_calls')!=44
                or a.get('task_ids')!=[t['id'] for t in p['tasks']] or not a.get('grant_id')
                or not a.get('run_id') or not a.get('authorized_by') or not a.get('authorized_at')
                or not a.get('run_directory') or Path(a['run_directory']).resolve()!=self.run_root):
            raise PermissionError('explicit code/protocol/task/budget/run-path-bound Gate 1 authorization required')
        return a

    def verify_inputs(self):
        for row in self.protocol['inputs']:
            path=(self.root/row['path']).resolve()
            if not path.is_relative_to(self.root) or not path.is_file() or file_hash(path)!=row['sha256']:
                raise GateStopped('input identity mismatch: '+row['path'])

    def __enter__(self):
        self.run_root.mkdir(parents=True,exist_ok=True);self.lock=FileLock(self.run_root/'gate1.lock');self.lock.__enter__()
        try:
            self.records=_journal(self.run_root/'ledger.jsonl')
            if not self.records:
                if (self.run_root/'ledger.jsonl').exists():raise LedgerCorrupt('empty existing ledger')
                if any(p.name!='gate1.lock' for p in self.run_root.iterdir()):raise LedgerCorrupt('missing ledger with existing run evidence; cannot reset budget')
                self._append('INIT',dict(protocol_sha256=file_hash(self.protocol_path),code_sha256=code_identity(),
                    run_id=self.auth['run_id'],grant_id=self.auth['grant_id'],authorization_sha256=file_hash(self.auth_path)))
            first=self.records[0]['payload']
            if (first['protocol_sha256']!=file_hash(self.protocol_path) or first['code_sha256']!=code_identity()
                    or first['run_id']!=self.auth['run_id'] or first['grant_id']!=self.auth['grant_id']
                    or first['authorization_sha256']!=file_hash(self.auth_path)):raise LedgerCorrupt('ledger identity differs from authorization')
            self.state=_fold(self.records,self.protocol,self.run_root)
            if self.state['active_call'] or self.state['active_task']:
                raise GateStopped('interrupted in-task/uncertain reservation; charged slots retained; independent recovery review required')
            if self.state['stopped']:raise GateStopped('frozen stop condition; no automatic retry or unused-slot transfer')
            if self.state['paused']:
                if not self.resume:raise GateStopped('explicit resume required at certified task boundary')
                self._append('RESUME',{})
            return self
        except BaseException:
            self.lock.__exit__(None,None,None);self.lock=None;raise

    def __exit__(self,exc_type,exc,tb):
        if exc is not None and self.state is not None and not self.state['stopped'] and not self.corrupt:
            self._append('STOP',dict(reason=repr(exc)))
        if self.lock is not None:self.lock.__exit__(exc_type,exc,tb);self.lock=None

    def _append(self,kind,payload):
        row=dict(index=len(self.records),previous=self.records[-1]['hash'] if self.records else '0'*64,kind=kind,payload=payload)
        row['hash']=identity(row)
        with (self.run_root/'ledger.jsonl').open('ab') as f:
            f.write((json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n').encode());f.flush();os.fsync(f.fileno())
        self.records.append(row)
        self.state=_fold(self.records,self.protocol,self.run_root)

    def _ready(self):
        if self.lock is None or self.state is None:raise GateStopped('controller lock not held')
        if self.corrupt:raise LedgerCorrupt('corrupt active ledger; no further calls')
        try:
            disk=_journal(self.run_root/'ledger.jsonl')
            if len(disk)!=len(self.records) or disk[-1]['hash']!=self.records[-1]['hash']:
                raise LedgerCorrupt('active ledger was replaced/truncated/deleted')
        except LedgerCorrupt:
            self.corrupt=True;raise
        if self.state['stopped'] or self.state['done'] or self.state['paused']:raise GateStopped('stage stopped/complete/paused')
        try:
            a=self._authorization()
            if a!=self.auth:raise GateStopped('authorization changed/revoked; no new call')
            self.verify_inputs()
        except BaseException as exc:
            self._append('STOP',dict(reason=repr(exc)));raise

    def begin_task(self,task_id,model):
        self._ready()
        tasks=self.protocol['tasks'];expected=tasks[len(self.state['completed'])]
        if self.state['active_task'] or task_id!=expected['id'] or model.fingerprint()!=expected['model_sha256']:
            self._append('STOP',dict(reason='duplicate/out-of-order/out-of-stage task or model'))
            raise GateStopped('duplicate/out-of-order/out-of-stage task or model identity')
        self._append('TASK_BEGIN',dict(task_id=task_id,model_sha256=model.fingerprint()))

    def validate_live_entry(self,task_id,model,authorization_path,protocol_path,output_path):
        self._ready();task=next((t for t in self.protocol['tasks'] if t['id']==task_id),None)
        if (task is None or self.state['active_task']!=task_id or Path(authorization_path).resolve()!=self.auth_path
                or model.fingerprint()!=task['model_sha256'] or file_hash(protocol_path)!=task['instance_protocol_sha256']
                or Path(output_path).resolve()!=self.run_root/'tasks'/task_id):
            raise GateStopped('live entry is outside the bound Gate 1 task/run')

    def invoke(self,task_id,model,sense,raw,provider,fixed=(),membership=None):
        """Reserve durably just before provider calls optimize; every failure is charged."""
        self._ready();index=len(self.state['charged'])
        if index>=44:raise GateStopped('global Gate 1 optimize limit exhausted')
        call=self.protocol['calls'][index]
        actual_fixed=sorted(equality_key(e,v) for e,v in fixed)
        if (self.state['active_call'] or call['task_id']!=task_id or self.state['active_task']!=task_id
                or call['sense']!=sense or identity(call['objective'])!=identity(raw)
                or call['fixed_equalities']!=actual_fixed or call['candidate_policy']!=membership
                or call['model_sha256']!=model.fingerprint()):
            self._append('STOP',dict(reason='unexpected call identity/objective/fixation; no optimization performed'))
            raise GateStopped('call is not the next frozen Gate 1 slot')
        artifact=self.run_root/'calls'/(call['id']+'.json')
        if artifact.exists():
            self._append('STOP',dict(reason='existing call evidence without a matching completed slot'))
            raise LedgerCorrupt('call evidence exists; cannot reoptimize/overwrite')
        self._append('CALL_RESERVED',dict(call_id=call['id'],original_call_id=call['original_call_id'],task_id=task_id,
                                        model_sha256=model.fingerprint(),objective_sha256=identity(raw)))
        artifact.parent.mkdir(exist_ok=True)
        record=None
        try:
            record=provider()
            record=dict(record,gate1_call_id=call['id'],original_call_id=call['original_call_id'])
            if record['status']!=call['expected_status']:raise GateStopped('unexpected/uncertified termination')
            if record['status']=='INFEASIBLE':
                if record.get('values') or record.get('solution_count',0):raise GateStopped('infeasible record contains solution')
                certificate=dict(type='EXPECTED_INFEASIBLE_NOT_ZERO_SERVICE')
            else:
                objective=Expr({n:F(v)/raw['scale'] for n,v in raw['terms'].items()},F(raw['constant'])/raw['scale'])
                value,values=certify(model,record,objective,fixed)
                if value!=F(call['expected_value']):raise GateStopped('independent exact target mismatch')
                certificate=dict(type='OPTIMAL_ORIGINAL_RATIONAL_ROWS_AND_BOUND',exact_objective=str(value))
            payload=dict(call_id=call['id'],raw_result=record,certificate=certificate,accepted=True)
            with artifact.open('x',encoding='utf-8') as f:json.dump(payload,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
            self._append('CALL_FINISHED',dict(call_id=call['id'],accepted=True,artifact=artifact.relative_to(self.run_root).as_posix(),artifact_sha256=file_hash(artifact)))
            return record
        except BaseException as exc:
            if not artifact.exists():
                with artifact.open('x',encoding='utf-8') as f:json.dump(dict(call_id=call['id'],raw_result=record,error=repr(exc),accepted=False),f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
            self._append('CALL_FINISHED',dict(call_id=call['id'],accepted=False,artifact=artifact.relative_to(self.run_root).as_posix(),artifact_sha256=file_hash(artifact)))
            raise

    def finish_task(self,task_id,result_path):
        self._ready();task=next(t for t in self.protocol['tasks'] if t['id']==task_id)
        if self.state['active_task']!=task_id or not set(task['call_ids'])<=set(self.state['accepted']):raise GateStopped('task is not fully certified')
        result=json.loads(Path(result_path).read_text(encoding='utf-8'))
        if result['status']!=task['expected_outcome']:raise GateStopped('task final certificate mismatch')
        if task['expected_outcome']=='LEXICOGRAPHIC_OPTIMAL_CERTIFIED':
            expected=json.loads((self.root/task['case_file']).read_text(encoding='utf-8'))['expected']
            analysis=result['policy_analysis']
            if (result['service']!=str(expected['service']) or F(result['cost'])!=F(expected['cost'])
                    or analysis['cohort_ranges']!=expected['terminal_ranges']
                    or {identity(p) for p in analysis['joint_terminal_policies']}!={identity(p) for p in expected['terminal_policies']}):
                raise GateStopped('final independent target/range/joint-set mismatch')
        elif result.get('service') is not None or result.get('cost') is not None:raise GateStopped('infeasible task must retain NULL')
        path=Path(result_path).resolve()
        if not path.is_relative_to(self.run_root):raise GateStopped('result outside bound run directory')
        marker=verify_result_archive(path.parent,len(task['call_ids']))
        if marker['mathematical_status']!=result['status']:raise GateStopped('archive status mismatch')
        self._append('TASK_COMPLETED',dict(task_id=task_id,artifact=path.relative_to(self.run_root).as_posix(),artifact_sha256=file_hash(path),
            archive_manifest_sha256=file_hash(path.parent/'sha256_manifest.json'),completion_sha256=file_hash(path.parent/'completion.json')))
        if len(self.state['completed'])==12:self._append('GATE_COMPLETE',dict(stage='GATE_1',calls=len(self.state['charged'])))

    def pause(self):
        self._ready()
        if self.state['active_task'] or self.state['active_call']:raise GateStopped('pause only at certified task boundary')
        self._append('PAUSE',{})

    def status(self):
        return dict(stage='GATE_1',charged_optimize_slots=len(self.state['charged']),accepted_calls=len(self.state['accepted']),
                    remaining_slots=44-len(self.state['charged']),completed_tasks=list(self.state['completed']),
                    uncertain_reserved_call=self.state['active_call'],stopped=self.state['stopped'],paused=self.state['paused'],
                    gate_complete=self.state['done'],automatic_gate2=False)


def inspect_status(protocol_path,run_directory):
    """Read-only status, including an uncertain interrupted reservation; no auth grant."""
    root=Path(run_directory).resolve()
    if not root.exists():return dict(stage='GATE_1',status='NOT_STARTED',charged_optimize_slots=0,remaining_slots=44)
    protocol=json.loads(Path(protocol_path).read_text(encoding='utf-8'))
    with FileLock(root/'gate1.lock'):
        rows=_journal(root/'ledger.jsonl')
        if not rows:raise LedgerCorrupt('missing/empty existing ledger')
        if rows[0]['payload']['protocol_sha256']!=file_hash(protocol_path):raise LedgerCorrupt('status protocol identity mismatch')
        state=_fold(rows,protocol,root)
    return dict(stage='GATE_1',charged_optimize_slots=len(state['charged']),remaining_slots=44-len(state['charged']),
                completed_tasks=state['completed'],uncertain_reserved_call=state['active_call'],
                stopped=state['stopped'],paused=state['paused'],gate_complete=state['done'],automatic_gate2=False)

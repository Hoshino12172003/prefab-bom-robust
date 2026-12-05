"""Mock and real Windows sharing-lock regressions, with no solver imports."""
from pathlib import Path
import ctypes,json,os,threading,time
import pytest
from test_oracle_pilot_preflight import ctx,base_context,no_solver_or_ml_import,allow,packet,ROOT
from scenario_agent.oracle_pilot import atomic_io,engine,contract
from scenario_agent.oracle_pilot.contract import Context,load,atomic
from scenario_agent.diagnostics.intervention_aligned import digest


def windows_probe(folder,persistent=False):
    """Hold a real read handle without FILE_SHARE_DELETE; never touch production files."""
    path=Path(folder)/'phase.json';path.write_text('{"old":true}',encoding='utf-8')
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateFileW.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p]
    kernel.CreateFileW.restype=ctypes.c_void_p;kernel.CloseHandle.argtypes=[ctypes.c_void_p]
    handle=kernel.CreateFileW(str(path),0x80000000,1,None,3,0x80,None)
    if handle==ctypes.c_void_p(-1).value:raise ctypes.WinError(ctypes.get_last_error())
    closed=threading.Event()
    def close():kernel.CloseHandle(handle);closed.set()
    timer=None
    if not persistent:timer=threading.Timer(.25,close);timer.start()
    start=time.monotonic();error=None
    try:atomic(path,dict(new=True))
    except OSError as e:error=dict(winerror=e.winerror,error=str(e))
    finally:
        if timer:timer.join()
        if not closed.is_set():close()
    events=[json.loads(line) for p in Path(folder).glob('*.retry.jsonl') for line in p.read_text(encoding='utf-8').splitlines()]
    return dict(persistent=persistent,elapsed_seconds=time.monotonic()-start,error=error,events=events,
                value=load(path),reader_closed=closed.is_set(),reader_share_mode='FILE_SHARE_READ; no FILE_SHARE_DELETE')


def test_transient_winerror5_retries_then_atomically_succeeds(tmp_path,monkeypatch):
    original=atomic_io.os.replace;calls=[];waits=[]
    def replace(src,dst):
        calls.append(src)
        if len(calls)<3:
            e=PermissionError(13,'simulated sharing conflict');e.winerror=5;raise e
        original(src,dst)
    monkeypatch.setattr(atomic_io.os,'replace',replace);monkeypatch.setattr(atomic_io.time,'sleep',waits.append)
    atomic(tmp_path/'x.json',{'x':1});assert waits==[.1,.2] and load(tmp_path/'x.json')=={'x':1}
    logs=[json.loads(x) for f in tmp_path.glob('*.retry.jsonl') for x in f.read_text().splitlines()]
    assert all(r['writer_handle_closed'] for r in logs)


def test_persistent_winerror5_is_bounded(tmp_path,monkeypatch):
    calls=[];waits=[]
    def replace(*args):
        calls.append(1);e=PermissionError(13,'persistent');e.winerror=5;raise e
    monkeypatch.setattr(atomic_io.os,'replace',replace);monkeypatch.setattr(atomic_io.time,'sleep',waits.append)
    with pytest.raises(PermissionError):atomic(tmp_path/'x.json',{'x':1})
    assert len(calls)==7 and waits==list(atomic_io.BACKOFF_SECONDS) and not (tmp_path/'x.json').exists()


def test_nonretryable_error_propagates_immediately(tmp_path,monkeypatch):
    def fail(*args):e=OSError(28,'disk full');e.winerror=112;raise e
    monkeypatch.setattr(atomic_io.os,'replace',fail);monkeypatch.setattr(atomic_io.time,'sleep',lambda n:pytest.fail('No retry'))
    with pytest.raises(OSError,match='disk full'):atomic(tmp_path/'x.json',{})


@pytest.mark.skipif(os.name!='nt',reason='Requires Windows sharing semantics')
def test_real_windows_read_sharing_conflict_then_release(tmp_path):
    r=windows_probe(tmp_path);assert r['error'] is None and r['value']=={'new':True} and r['events'] and r['reader_closed']
    assert all(e['winerror'] in (5,32,33) for e in r['events'])


@pytest.mark.skipif(os.name!='nt',reason='Requires Windows sharing semantics')
def test_real_windows_persistent_lock_exhausts_without_overwrite(tmp_path):
    r=windows_probe(tmp_path,True);assert r['error'] and len(r['events'])==7 and r['value']=={'old':True}


def test_unique_temporary_names_and_sha_integrity(tmp_path,monkeypatch):
    original=atomic_io.os.replace;names=[]
    def replace(src,dst):names.append(Path(src).name);original(src,dst)
    monkeypatch.setattr(atomic_io.os,'replace',replace)
    for i in range(12):atomic(tmp_path/'x.json',{'i':i})
    assert len(set(names))==12 and load(tmp_path/'x.json')=={'i':11}


def test_checkpoint_sha_mismatch_fails_closed(ctx,monkeypatch):
    allow(ctx);engine.run_jobs(ctx,packet);p=next((ctx.state/'cells').glob('*.json'));before=p.read_bytes()
    p.write_bytes(before+b'corrupt')
    with pytest.raises(ValueError,match='Corrupt checkpoint'):engine.run_jobs(ctx,lambda *a:pytest.fail('No re-optimize'))


def test_actual_61_registered_cells_immutable_and_37_pending():
    c=Context(ROOT);registry=load(c.review/'checkpoint_registry.json')
    for key,e in registry.items():assert digest(ROOT/e['checkpoint_path'])==e['checkpoint_sha256']
    states=[engine.cell_state(c,q)['state'] for q in c.queries]
    assert states.count('CERTIFIED')==61 and states.count('PENDING_INFRASTRUCTURE_RECOVERY')==1 and states.count('PENDING')==36


def test_recovery_authorization_is_pending_only_and_requires_explicit_grant(ctx,monkeypatch):
    # Simulate the independently registered before-optimize state without touching actual state.
    q=ctx.queries[0]
    with pytest.raises(ValueError,match='EXECUTION_AUTHORIZED_FALSE'):engine.run_jobs(ctx,lambda *a:pytest.fail('No optimize'))
    folder=engine.attempts_dir(ctx,q)/'001-old';atomic(folder/'intent.json',{'old':True})
    original=engine.cell_state
    monkeypatch.setattr(engine,'cell_state',lambda c,r:dict(state='PENDING_INFRASTRUCTURE_RECOVERY') if not (ctx.state/'cells').exists() else original(c,r))
    ctx.authorize(ctx.audit['protocol_id'],pending_only=True)
    assert ctx.grant()['attempt_limits'][q['query_id']]==2
    ctx.revoke()
    with pytest.raises(ValueError,match='EXECUTION_AUTHORIZED_FALSE'):engine.run_jobs(ctx,lambda *a:pytest.fail('Revoked'))


def test_new_exact_orphan_overrides_old_failed_checkpoint_without_optimization(ctx,monkeypatch):
    from scenario_agent.oracle_pilot.contract import fingerprint
    q=ctx.queries[0];old=dict(query_signature='old-audited-signature',certificate_valid=False,Q_exact=None)
    atomic(ctx.state/'cells'/(q['query_id']+'.json'),dict(result=old,result_sha256=fingerprint(old)))
    entry=dict(query_signature=old['query_signature'],infrastructure_before_optimize=True)
    monkeypatch.setattr(ctx,'registered_parent_result',lambda *args:entry)
    older=engine.attempts_dir(ctx,q)/'001-old'
    atomic(older/'intent.json',dict(query_signature=old['query_signature']))
    atomic(older/'result.json',old)
    newer=engine.attempts_dir(ctx,q)/'002-completed'
    atomic(newer/'intent.json',dict(query_signature=engine.query_signature(ctx,q)))
    atomic(newer/'packet.json',packet(ctx,q,newer))
    assert engine.cell_state(ctx,q)['state']=='RECOVERABLE_CERTIFIED_RESULT'
    ctx.authorize(ctx.audit['protocol_id'],pending_only=True)
    result=engine.run_jobs(ctx,lambda *args:pytest.fail('Must promote existing certificate, never optimize again'))
    assert result['complete'] and len(list(engine.attempts_dir(ctx,q).glob('*/intent.json')))==2

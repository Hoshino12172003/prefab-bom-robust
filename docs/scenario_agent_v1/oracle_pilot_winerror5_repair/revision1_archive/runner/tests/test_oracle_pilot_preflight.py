"""No optimization: production contracts + temporary grants + synthetic solver packets only."""
import builtins,copy,json,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest
from scipy.sparse import csr_matrix,save_npz

from scenario_agent.oracle_pilot import contract,engine
from scenario_agent.oracle_pilot.contract import Context,atomic,load,canonical
from scenario_agent.oracle_pilot.cli import main
from scenario_agent.oracle_pilot.worker import solve
from scenario_agent.diagnostics.intervention_aligned import digest,write_csv

ROOT=Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def no_solver_or_ml_import(monkeypatch):
    original=builtins.__import__
    def guarded(name,*args,**kwargs):
        if name.split('.')[0] in ('gurobipy','sklearn'):raise AssertionError('Solver/ML import forbidden in preflight tests')
        return original(name,*args,**kwargs)
    monkeypatch.setattr(builtins,'__import__',guarded)


@pytest.fixture(scope='module')
def base_context():
    import tempfile
    with tempfile.TemporaryDirectory(prefix='pilot-fixture-') as folder:
        yield Context(ROOT,state=Path(folder)/'state')


@pytest.fixture
def ctx(base_context,tmp_path):
    c=copy.copy(base_context);c.state=tmp_path/'state';c.review=tmp_path/'review'
    atomic(c.review/'runtime_binding.json',c.binding)
    atomic(c.review/'preflight_audit.json',dict(INDEPENDENT_PREFLIGHT='PASS',test_fixture_only=True))
    write_csv(c.review/'sha256_manifest.csv',[dict(path=p.name,sha256=digest(p)) for p in sorted(c.review.iterdir())])
    c.queries=[q for q in c.queries if q['execution_action']=='NEW_EXACT_SOLVE'][:1]
    return c


def allow(ctx):ctx.authorize(ctx.audit['protocol_id'])


def packet(ctx,q,folder,**updates):
    """Synthetic one-row witness with the frozen column count, never a historical/real label."""
    n=75810;x=np.zeros(n);x[0]=1;objective=x.copy()
    save_npz(folder/'matrix.npz',csr_matrix(([1],([0],[0])),shape=(1,n)))
    np.savez_compressed(folder/'primal.npz',raw_X=x,integer_X=x,LB=np.zeros(n),UB=np.full(n,10),rhs=np.array([1]),sense=np.array(['=']),objective=objective)
    (folder/'model.mps').write_text('SYNTHETIC TEST ONLY',encoding='utf-8')
    (folder/'solver.log').write_text('STUB: NO SOLVER',encoding='utf-8')
    r=dict(status=2,SolCount=1,ObjVal=1,ObjBound=1,MIPGap=0,ConstrVio=0,BoundVio=0,IntVio=0,ObjCon=0,
           solver_version='13.0.1',solver_parameters=ctx.solver['parameters'],model_instance_id=q['model_instance_id'],
           objective_version=q['objective_version'],source_hashes=ctx.audit['source_sha256'],
           matrix_path=str(folder/'matrix.npz'),primal_path=str(folder/'primal.npz'),model_fingerprint=digest(folder/'model.mps'))
    from scenario_agent.oracle_pilot.native_io import VERSION
    receipts={key:dict(destination=str(folder/name),sha256=digest(folder/name),temporary_removed=True,sha256_verified=True,gurobi_closed_before_archive=True) for key,name in (('log','solver.log'),('model','model.mps'))}
    atomic(folder/'native_io_archive.json',dict(version=VERSION,artifacts=receipts))
    r.update(native_io_version=VERSION,native_archive_path=str(folder/'native_io_archive.json'),fixed_policy=json.loads(q['fixed_policy']),applied_effective_rhs_id=q['effective_rhs_id'])
    r['artifact_sha256']={str(p):digest(p) for p in folder.iterdir() if p.name in ('matrix.npz','primal.npz','model.mps','solver.log','native_io_archive.json')}
    r.update(updates);return r


def test_frozen_matrix_and_pure_dry_run(base_context,capsys):
    c=base_context.counts
    assert [c[k] for k in ('planned_matrix_cells','certified_historical_reuse','new_risk_oracle_queries','new_nominal_oracle_queries','total_new_oracle_queries')]==[98,7,79,12,91]
    assert not base_context.state.exists()
    assert main(['--root',str(ROOT),'--state-dir',str(base_context.state),'dry-run'])==0
    assert json.loads(capsys.readouterr().out)['solver_calls']==0
    assert not base_context.state.exists()


def test_all_solve_entries_refuse_false_authorization(ctx):
    calls=[]
    with pytest.raises(ValueError,match='EXECUTION_AUTHORIZED_FALSE'):engine.run_jobs(ctx,lambda *a:calls.append(a))
    with pytest.raises(ValueError,match='EXECUTION_AUTHORIZED_FALSE'):solve(ctx,ctx.queries[0],ctx.state)
    assert calls==[] and not ctx.state.exists() and 'gurobipy' not in sys.modules


def test_frozen_hash_mismatch_refused(tmp_path,monkeypatch):
    import shutil
    folder=tmp_path/'protocol';shutil.copytree(ROOT/contract.PROTOCOL,folder)
    with (folder/'frozen_policy_manifest.csv').open('a') as f:f.write('tampered')
    monkeypatch.setattr(contract,'PROTOCOL',str(folder))
    with pytest.raises(ValueError,match='SHA mismatch'):contract.verify_protocol(ROOT)


def test_duplicate_query_refused(monkeypatch):
    original=contract.read
    def duplicate(path):
        rows=original(path)
        if path.name=='frozen_oracle_query_manifest.csv':rows[-1]=dict(rows[0])
        return rows
    monkeypatch.setattr(contract,'read',duplicate)
    with pytest.raises(ValueError,match='Duplicate/missing'):contract.verify_protocol(ROOT)


def test_auth_requires_exact_identity_and_revocation(ctx):
    with pytest.raises(ValueError,match='Explicit protocol'):ctx.authorize('wrong')
    allow(ctx);assert ctx.grant()['execution_authorized']
    ctx.revoke()
    with pytest.raises(ValueError,match='EXECUTION_AUTHORIZED_FALSE'):ctx.require_authorized()
    assert load(ROOT/contract.PROTOCOL/'execution_authorization.json')['execution_authorized'] is False


def test_valid_checkpoint_is_never_resolved_twice(ctx):
    allow(ctx);calls=[]
    def backend(*args):calls.append(1);return packet(*args)
    assert engine.run_jobs(ctx,backend)['complete']
    assert engine.run_jobs(ctx,backend)['complete']
    assert calls==[1]
    result=engine.cell_state(ctx,ctx.queries[0])['result']
    assert result['Q_exact']==1 and result['query_id']==ctx.queries[0]['query_id']
    assert set(ctx.solver['result_schema']['result_fields'])<=result.keys()


def test_corrupt_checkpoint_blocks_not_overwrites(ctx):
    allow(ctx);engine.run_jobs(ctx,packet)
    path=next((ctx.state/'cells').glob('*.json'));path.write_text('{broken',encoding='utf-8')
    with pytest.raises(ValueError,match='Corrupt checkpoint'):engine.run_jobs(ctx,lambda *a:pytest.fail('No solve allowed'))
    assert path.read_text()=='{broken'


@pytest.mark.parametrize('status',[9,17,13,'OUT_OF_MEMORY'])
def test_timeout_memory_suboptimal_never_exact_or_auto_retried(ctx,status):
    allow(ctx);calls=[]
    def backend(*args):calls.append(1);return packet(*args,status=status)
    result=engine.run_jobs(ctx,backend);assert not result['complete']
    r=engine.cell_state(ctx,ctx.queries[0])['result']
    assert not r['certificate_valid'] and r['Q_exact'] is None and r['packet']['status']==status
    engine.run_jobs(ctx,backend);assert len(calls)==1


@pytest.mark.parametrize('updates',[dict(ObjBound=2),dict(MIPGap=.1),dict(ConstrVio=1e-3),dict(model_instance_id='wrong'),dict(solver_version='13.0.0')])
def test_false_certificates_remain_failed(ctx,updates):
    allow(ctx);engine.run_jobs(ctx,lambda *a:packet(*a,**updates))
    r=engine.cell_state(ctx,ctx.queries[0])['result']
    assert not r['certificate_valid'] and r['Q_exact'] is None


def test_interruption_is_retained_retry_requires_new_grant(ctx):
    allow(ctx)
    def interrupt(*args):raise KeyboardInterrupt('simulated')
    with pytest.raises(KeyboardInterrupt):engine.run_jobs(ctx,interrupt)
    attempts=engine.attempts_dir(ctx,ctx.queries[0]);assert len(list(attempts.glob('*/result.json')))==1
    assert not engine.run_jobs(ctx,lambda *a:pytest.fail('Implicit retry'))['complete']
    ctx.authorize(ctx.audit['protocol_id'],allow_retry_failed=True)
    assert engine.run_jobs(ctx,packet)['complete']
    assert len(list(attempts.glob('*/result.json')))==2


def test_orphan_certified_worker_packet_recovered_without_solve(ctx):
    allow(ctx);q=ctx.queries[0];folder=engine.attempts_dir(ctx,q)/'001-orphan'
    atomic(folder/'intent.json',dict(query_signature=engine.query_signature(ctx,q)))
    atomic(folder/'packet.json',packet(ctx,q,folder))
    assert engine.run_jobs(ctx,lambda *a:pytest.fail('Already exact: no solve'))['complete']


def test_historical_reuse_never_calls_backend(ctx,base_context):
    ctx.queries=[q for q in base_context.queries if q['cell_status']=='REUSE_CERTIFIED'];allow(ctx)
    s=engine.run_jobs(ctx,lambda *a:pytest.fail('Historical reuse cannot solve'))
    assert s['certified']==7 and s['complete']


def test_low_ram_blocks_worker_creation(ctx,monkeypatch):
    import psutil
    monkeypatch.setattr(psutil,'virtual_memory',lambda:SimpleNamespace(available=1))
    monkeypatch.setattr(subprocess,'Popen',lambda *a,**k:pytest.fail('No worker permitted'))
    with pytest.raises(ValueError,match='RAM'):engine.WorkerBackend()(ctx,ctx.queries[0],ctx.state)


@pytest.mark.parametrize('failure',['RSS','wall'])
def test_process_guards_terminate_and_retain_stdout(ctx,monkeypatch,failure):
    import psutil
    q=ctx.queries[0];folder=ctx.state/'guard';folder.mkdir(parents=True)
    child=SimpleNamespace(pid=123,returncode=None,terminated=False)
    child.poll=lambda:None if not child.terminated else -1
    def terminate():child.terminated=True
    child.terminate=terminate;child.wait=lambda **kw:None
    monkeypatch.setattr(subprocess,'Popen',lambda *a,**kw:child)
    monkeypatch.setattr(psutil,'virtual_memory',lambda:SimpleNamespace(available=16e9))
    monkeypatch.setattr(psutil,'Process',lambda pid:SimpleNamespace(memory_info=lambda:SimpleNamespace(rss=7e9 if failure=='RSS' else 1)))
    monkeypatch.setattr(ctx,'require_authorized',lambda *a:None)
    ticks=iter([0,241]);monkeypatch.setattr(engine.time,'monotonic',lambda:next(ticks))
    with pytest.raises(ValueError,match='guard exceeded'):engine.WorkerBackend()(ctx,q,folder)
    assert child.terminated and (folder/'worker_stdout.log').is_file()


def test_live_code_binding_change_blocks_grant(ctx,monkeypatch):
    allow(ctx);monkeypatch.setattr(contract,'runtime_binding',lambda *a:{'changed':True})
    with pytest.raises(ValueError,match='identity changed'):ctx.grant()


def test_powershell_commands_safe_in_temporary_state(ctx):
    wrapper=ROOT/'scripts/run_scenario_agent_oracle_pilot.py'
    prefix=[sys.executable,str(wrapper),'--state-dir',str(ctx.state),'--review-dir',str(ctx.review)]
    def command(name,*extra):
        script='& '+' '.join("'"+x.replace("'","''")+"'" for x in prefix+[name,*extra])+'\nexit $LASTEXITCODE'
        return subprocess.run(['powershell','-NoProfile','-Command',script],capture_output=True,text=True,encoding='utf-8',errors='replace')
    assert command('authorize','--confirm-protocol',ctx.audit['protocol_id']).returncode==0
    assert command('status').returncode==0
    # Grant is revoked before testing run/resume; both real commands must refuse before worker creation.
    assert command('revoke').returncode==0
    for name in ('run','resume'):
        r=command(name);assert r.returncode==2 and 'EXECUTION_AUTHORIZED_FALSE' in r.stdout
    assert command('integrity').returncode==3  # Incomplete, retained as pending.
    assert command('dry-run').returncode==0
    assert not (ctx.state/'attempts').exists()

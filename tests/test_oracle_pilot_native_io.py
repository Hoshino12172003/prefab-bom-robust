"""Targeted infrastructure regression tests; no Gurobi/ML imports or optimization."""
from pathlib import Path
import json
import pytest
from test_oracle_pilot_preflight import ctx,base_context,no_solver_or_ml_import,packet,allow
from scenario_agent.oracle_pilot import native_io,engine,contract
from scenario_agent.oracle_pilot.contract import Context,load
from scenario_agent.diagnostics.intervention_aligned import digest


def test_missing_staging_parent_is_created(tmp_path):
    root=tmp_path/'absent'/'logs';p=native_io.reserve('run','query','attempt',root)
    assert p.is_file() and root.is_dir()


def test_non_ascii_native_path_is_refused(tmp_path):
    with pytest.raises(ValueError,match='short ASCII'):native_io.reserve('run','query','attempt',tmp_path/'中文')


def test_ascii_archive_verified_and_source_removed(tmp_path):
    root=tmp_path/'stage';source=native_io.reserve('run','query','attempt',root);source.write_bytes(b'raw solver log')
    dest=tmp_path/'archive'/'日志'/'solver.log'
    r=native_io.archive_and_remove(source,dest,root)
    assert r['sha256']==digest(dest) and not source.exists() and r['temporary_removed']


def test_staging_filename_collision_does_not_overwrite(tmp_path):
    p=native_io.reserve('run','query','attempt',tmp_path);p.write_bytes(b'first')
    with pytest.raises(FileExistsError):native_io.reserve('run','query','attempt',tmp_path)
    assert p.read_bytes()==b'first'


def test_archive_copy_failure_retains_temporary_log(tmp_path,monkeypatch):
    source=native_io.reserve('r','q','a',tmp_path);source.write_bytes(b'evidence')
    def fail(*args):raise OSError('simulated archive permission failure')
    monkeypatch.setattr(native_io.shutil,'copyfile',fail)
    with pytest.raises(native_io.InfrastructureError,match='ARCHIVE_FAILED'):native_io.archive_and_remove(source,tmp_path/'archive'/'solver.log',tmp_path)
    assert source.read_bytes()==b'evidence'


def test_archive_sha_mismatch_keeps_source(tmp_path,monkeypatch):
    source=native_io.reserve('r','q','a',tmp_path);source.write_bytes(b'evidence')
    monkeypatch.setattr(native_io.shutil,'copyfile',lambda src,dst:Path(dst).write_bytes(b'corrupt'))
    with pytest.raises(native_io.InfrastructureError,match='SHA256 mismatch'):native_io.archive_and_remove(source,tmp_path/'archive'/'solver.log',tmp_path)
    assert source.exists()


def test_archive_destination_collision_keeps_source(tmp_path):
    source=native_io.reserve('r','q','a',tmp_path);dest=tmp_path/'solver.log';dest.write_bytes(b'old')
    with pytest.raises(ValueError,match='overwrite'):native_io.archive_and_remove(source,dest,tmp_path)
    assert source.exists() and dest.read_bytes()==b'old'


def test_gurobi_10013_propagates_but_closed_log_archives(ctx,monkeypatch,tmp_path):
    import tempfile
    with tempfile.TemporaryDirectory(prefix='gplog-') as stage:
        allow(ctx);monkeypatch.setattr(native_io,'STAGING_ROOT',Path(stage))
        q=ctx.queries[0];folder=ctx.state/'test_attempt';folder.mkdir(parents=True)
        class Simulated10013(Exception):errno=10013
        with pytest.raises(Simulated10013):
            with native_io.staged_outputs(ctx,q,folder) as paths:
                paths['log'].write_bytes(b'raw failure evidence');raise Simulated10013('Unable to write file')
        assert (folder/'solver.log').read_bytes()==b'raw failure evidence'
        assert not list(native_io.STAGING_ROOT.iterdir())


def test_failed_before_optimize_identity_recovers_without_touching_old_checkpoint(base_context):
    root=base_context.root;legacy=root/contract.LEGACY_STATE
    original=load(root/'docs/scenario_agent_v1/oracle_pilot_execution/execution_audit.json')
    q=next(q for q in base_context.queries if q['execution_action']=='NEW_EXACT_SOLVE')
    old=legacy/'cells'/(q['query_id']+'.json');before=digest(old)
    assert original['failure']['query_id']==q['query_id'] and original['Gurobi_optimize_calls']==0
    assert engine.cell_state(base_context,q)['state']=='PENDING'
    with pytest.raises(ValueError,match='Legacy execution state is immutable'):Context(root,legacy)
    assert digest(old)==before


def test_revoke_refuses_real_backend_before_spawn(ctx,monkeypatch):
    allow(ctx);ctx.revoke();monkeypatch.setattr(engine,'WorkerBackend',lambda:pytest.fail('No worker after revoke'))
    with pytest.raises(ValueError,match='EXECUTION_AUTHORIZED_FALSE'):engine.run_jobs(ctx)


def test_first_three_grant_cannot_start_other_queries(ctx,base_context):
    ctx.queries=base_context.queries;ctx.authorize(ctx.audit['protocol_id'],query_limit=3)
    calls=[]
    def backend(c,q,folder):calls.append(q['query_id']);return packet(c,q,folder)
    r=engine.run_jobs(ctx,backend)
    assert calls==[q['query_id'] for q in ctx.queries if q['execution_action']=='NEW_EXACT_SOLVE'][:3]
    assert len(ctx.grant()['attempt_limits'])==3 and r['certified']==10 and not r['complete']


def test_missing_log_archive_receipt_cannot_certify(ctx):
    allow(ctx)
    def backend(*args):
        p=packet(*args);p['native_io_version']='unreviewed';return p
    engine.run_jobs(ctx,backend)
    r=engine.cell_state(ctx,ctx.queries[0])['result'];assert not r['certificate_valid'] and r['Q_exact'] is None

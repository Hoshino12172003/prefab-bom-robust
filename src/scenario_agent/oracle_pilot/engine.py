"""Atomic attempt journal, independent integer-certificate checks and gated sequential dispatch."""
from pathlib import Path
import json,subprocess,sys,time,uuid

from .contract import atomic,load,fingerprint
from ..diagnostics.intervention_aligned import check,digest


class CheckpointCorrupt(ValueError):pass


def attempts_dir(ctx,q):return ctx.state/'attempts'/q['query_id'][-16:]


def certify_packet(packet,expected_variables=75810):
    """Recompute feasibility/objective from saved files, never trust a certificate flag alone."""
    import numpy as np
    from scipy.sparse import load_npz
    check(packet['status']==2 and packet['SolCount']>0,'Non-OPTIMAL/no incumbent')
    check(packet['ObjVal']==packet['ObjBound'] and packet['MIPGap']==0,'Objective/bound mismatch')
    check(packet['solver_version']=='13.0.1','Solver version mismatch')
    for key,h in packet['artifact_sha256'].items():check(digest(Path(key))==h,'Artifact hash mismatch')
    A=load_npz(packet['matrix_path']);d=np.load(packet['primal_path'],allow_pickle=False)
    x=d['integer_X'];raw=d['raw_X'];rhs=d['rhs'];sense=d['sense'];objective=d['objective']
    check(A.shape[1]==len(x)==expected_variables and len(rhs)==A.shape[0],'Unexpected recourse dimensions')
    check(set(sense)<=set('=<>') and len(sense)==len(rhs),'Unknown constraint sense')
    check(np.isfinite(raw).all() and np.isfinite(rhs).all() and np.isfinite(A.data).all(),'Nonfinite certificate')
    check(np.equal(x,np.rint(x)).all() and np.max(np.abs(raw-x),initial=0)<=1e-7,'Integer residual')
    check(np.equal(A.data,np.rint(A.data)).all() and np.equal(rhs,np.rint(rhs)).all(),'Noninteger row coefficients; certificate review required')
    check(np.equal(objective,np.rint(objective)).all(),'Noninteger objective')
    check(np.all(x>=d['LB']) and np.all(x<=d['UB']),'Integer bounds violation')
    check(max(packet['ConstrVio'],packet['BoundVio'],packet['IntVio'])<=1e-7,'Raw solver residual')
    # This instance has small integer coefficients/quantities; reject overflow risk before int64 evaluation.
    check(np.max(np.abs(x),initial=0)*float(np.max(np.asarray(abs(A).sum(axis=1)),initial=0))<2**62,'Integer matrix overflow risk')
    lhs=A.astype('int64')@x.astype('int64');rhs=rhs.astype('int64')
    check(np.all(lhs[sense=='=']==rhs[sense=='=']) and np.all(lhs[sense=='<']<=rhs[sense=='<']) and np.all(lhs[sense=='>']>=rhs[sense=='>']),'Exact matrix residual nonzero')
    check(int(x.astype('int64')@objective.astype('int64'))==packet['ObjVal'] and packet.get('ObjCon',0)==0,'Exact objective mismatch')
    return dict(Q_exact=int(packet['ObjVal']),exact_matrix_residual=0,integer_residual=float(np.max(np.abs(raw-x),initial=0)))


def query_signature(ctx,q):
    return fingerprint(dict(protocol=ctx.audit['protocol_id'],query=q,solver=ctx.solver,binding=ctx.binding))


def validate_result(ctx,q,r):
    if r['query_signature']!=query_signature(ctx,q):
        check(ctx.registered_parent_result(q,r) is not None,'Checkpoint query/source identity mismatch')
    for name,h in r.get('attempt_artifact_sha256',{}).items():
        check(Path(name).resolve().is_relative_to(ctx.state) and digest(Path(name))==h,'Attempt artifact changed')
    if r['certificate_valid']:
        if q['cell_status']=='REUSE_CERTIFIED':
            check(r['kind']=='HISTORICAL_REUSE' and r['Q_exact']==int(q['Q_reused']),'Invalid reused checkpoint')
        else:
            check(r['kind']=='NEW_SOLVE','Invalid result kind');packet_identity(ctx,q,r['packet'])
            for path in r['packet']['artifact_sha256']:check(Path(path).resolve().is_relative_to(ctx.state),'Artifact escaped run directory')
            c=certify_packet(r['packet']);check(c['Q_exact']==r['Q_exact'],'Checkpoint objective changed')
    else:check(r.get('Q_exact') is None,'Uncertified result must not contain exact label')
    return r


def packet_identity(ctx,q,packet):
    check(packet['solver_parameters']==ctx.solver['parameters'],'Parameter mismatch')
    check(packet['model_instance_id']==q['model_instance_id'] and packet['objective_version']==q['objective_version'],'Model/objective identity mismatch')
    check(packet['source_hashes']==ctx.audit['source_sha256'],'Source identity mismatch')
    if packet['status']==2:
        from .native_io import VERSION
        check(packet['fixed_policy']==json.loads(q['fixed_policy']) and packet['applied_effective_rhs_id']==q['effective_rhs_id'],'Applied fixed policy/RHS identity mismatch')
        check(packet['native_io_version']==VERSION,'Native artifact infrastructure version mismatch')
        receipt=load(packet['native_archive_path'])
        check(receipt['version']==VERSION and packet['native_archive_path'] in packet['artifact_sha256'],'Missing archive receipt identity')
        for key,name in (('model','model.mps'),('log','solver.log')):
            r=receipt['artifacts'][key];destination=Path(packet['matrix_path']).parent/name
            check(r['destination']==str(destination) and destination.stat().st_size>0 and r['sha256']==digest(destination) and r['temporary_removed'] and r['sha256_verified'] and r['gurobi_closed_before_archive'],'Native artifact archive not certified')
        for path in packet['artifact_sha256']:check(Path(path).resolve().is_relative_to(ctx.state),'Artifact escaped run directory')
        for key in ('matrix_path','primal_path'):check(packet[key] in packet['artifact_sha256'],'Missing certificate artifact hash')
        model=Path(packet['matrix_path']).parent/'model.mps';log=model.parent/'solver.log'
        check(str(model) in packet['artifact_sha256'] and str(log) in packet['artifact_sha256'],'Missing model/log hash')
        check(packet['model_fingerprint']==digest(model),'Model export fingerprint mismatch')


def save_cell(ctx,q,r):
    r.update(protocol_id=ctx.audit['protocol_id'],query_id=q['query_id'],model_instance_id=q['model_instance_id'],
             objective_version=q['objective_version'],policy_id=q['policy_id'],fixed_policy=json.loads(q['fixed_policy']),effective_rhs_id=q['effective_rhs_id'])
    packet=r.get('packet',{})
    for key in ctx.solver['result_schema']['result_fields']:
        if key not in r:r[key]=packet.get(key)
    r['log_sha256']=packet.get('artifact_sha256',{}).get(str(Path(packet.get('matrix_path','')).parent/'solver.log'))
    r['primal_sha256']=packet.get('artifact_sha256',{}).get(packet.get('primal_path'))
    atomic(ctx.state/'cells'/(q['query_id']+'.json'),dict(result=r,result_sha256=fingerprint(r)))


def cell_state(ctx,q):
    path=ctx.state/'cells'/(q['query_id']+'.json')
    if path.exists():
        try:
            c=load(path);check(fingerprint(c['result'])==c['result_sha256'],'Checkpoint payload hash mismatch')
            r=validate_result(ctx,q,c['result'])
            if r['certificate_valid']:return dict(state='CERTIFIED',result=r)
            failed=r
        except Exception as e:raise CheckpointCorrupt(f'{q["query_id"]}: {e}') from e
    parent_entry=None
    if path.exists() and failed['query_signature']!=query_signature(ctx,q):
        parent_entry=ctx.registered_parent_result(q,failed)
    attempts=sorted(attempts_dir(ctx,q).glob('*/intent.json'))
    for intent in attempts:
        intent_data=load(intent)
        if parent_entry and intent_data.get('query_signature')==parent_entry['query_signature']:
            # This immutable, audited failed attempt is not a candidate new certificate.
            # Continue scanning newer attempts before offering a new optimization budget.
            continue
        result=intent.parent/'result.json'
        if result.exists():
            try:
                r=validate_result(ctx,q,load(result))
                if r['certificate_valid']:return dict(state='RECOVERABLE_CERTIFIED_RESULT',result=r)
            except Exception as e:raise CheckpointCorrupt(f'Orphan result invalid: {e}') from e
        packet_file=intent.parent/'packet.json'
        if packet_file.exists():
            packet=load(packet_file)
            if packet.get('status')==2:
                try:
                    r=dict(query_signature=query_signature(ctx,q),kind='NEW_SOLVE',packet=packet,certificate_valid=True)
                    packet_identity(ctx,q,packet);r.update(certify_packet(packet));validate_result(ctx,q,r)
                    return dict(state='RECOVERABLE_CERTIFIED_RESULT',result=r)
                except Exception as e:raise CheckpointCorrupt(f'Orphan packet invalid: {e}') from e
    if parent_entry and parent_entry['infrastructure_before_optimize']:
        return dict(state='PENDING_INFRASTRUCTURE_RECOVERY',result=failed)
    return dict(state='FAILED',result=failed) if path.exists() else dict(state='INTERRUPTED' if attempts else 'PENDING')


def status(ctx):
    rows=[]
    for q in ctx.queries:
        try:s=cell_state(ctx,q)['state']
        except CheckpointCorrupt:s='CORRUPT'
        rows.append(dict(query_id=q['query_id'],state=s,cell_status=q['cell_status']))
    return dict(protocol_id=ctx.audit['protocol_id'],cells=rows,complete=all(r['state']=='CERTIFIED' for r in rows),
                certified=sum(r['state']=='CERTIFIED' for r in rows),corrupt=sum(r['state']=='CORRUPT' for r in rows))


def run_jobs(ctx,backend=None):
    ctx.require_authorized()  # Before backend creation, worker spawn, or solver import.
    check(not status(ctx)['corrupt'],'Corrupt checkpoint: manual review required')
    ctx.state.mkdir(parents=True,exist_ok=True)
    lock=ctx.state/'runner.lock'
    import psutil,os
    if lock.exists():
        old=load(lock);live=psutil.pid_exists(old['pid']) and psutil.Process(old['pid']).create_time()==old['create_time']
        check(not live,'Another runner is active')
        lock.rename(ctx.state/('runner.lock.stale.'+uuid.uuid4().hex))
    with lock.open('x',encoding='utf-8') as stream:stream.write(json.dumps(dict(pid=os.getpid(),create_time=psutil.Process().create_time())))
    try:
        backend=backend or WorkerBackend()
        for q in ctx.queries:
            grant=ctx.require_authorized()
            if q['execution_action']=='NEW_EXACT_SOLVE' and q['query_id'] not in grant['attempt_limits']:continue
            state=cell_state(ctx,q)
            if state['state']=='CERTIFIED':continue
            if state['state']=='RECOVERABLE_CERTIFIED_RESULT':save_cell(ctx,q,state['result']);continue
            signature=query_signature(ctx,q)
            if q['cell_status']=='REUSE_CERTIFIED':
                r=dict(query_signature=signature,kind='HISTORICAL_REUSE',certificate_valid=True,Q_exact=int(q['Q_reused']),source_file=q['reuse_source_file'],source_pointer=q['reuse_source_pointer'],source_log=q['reuse_log'])
                save_cell(ctx,q,r);continue
            count=len(list(attempts_dir(ctx,q).glob('*/intent.json')))
            if count>=grant['attempt_limits'][q['query_id']]:continue  # Preserve failure; no implicit retry.
            folder=attempts_dir(ctx,q)/f'{count+1:03d}-{uuid.uuid4().hex}'
            atomic(folder/'intent.json',dict(query=q,query_signature=signature,authorization_id=grant['authorization_id'],attempt=count+1))
            try:
                packet=backend(ctx,q,folder)
                r=dict(query_signature=signature,kind='NEW_SOLVE',attempt_id=folder.name,packet=packet,certificate_valid=False,Q_exact=None)
                try:packet_identity(ctx,q,packet);r.update(certify_packet(packet));r['certificate_valid']=True
                except Exception as e:r.update(Q_exact=None,failure_reason=str(e))
            except BaseException as e:
                r=dict(query_signature=signature,kind='NEW_SOLVE',attempt_id=folder.name,certificate_valid=False,Q_exact=None,failure_reason=type(e).__name__+': '+str(e))
                r['attempt_artifact_sha256']={str(p):digest(p) for p in folder.iterdir() if p.is_file() and p.name!='result.json'}
                atomic(folder/'result.json',r);save_cell(ctx,q,r)
                if isinstance(e,(KeyboardInterrupt,SystemExit)):raise
                continue
            r['attempt_artifact_sha256']={str(p):digest(p) for p in folder.iterdir() if p.is_file() and p.name!='result.json'}
            atomic(folder/'result.json',r);save_cell(ctx,q,r)
        return status(ctx)
    finally:
        # Only our own nonrecursive lock is removed; attempts/results are never deleted.
        lock.unlink(missing_ok=True)


class WorkerBackend:
    def __call__(self,ctx,q,folder):
        import psutil,shutil
        check(psutil.virtual_memory().available>=8e9,'Insufficient available RAM')
        check(shutil.disk_usage(ctx.state).free>=10e9,'Insufficient disk')
        args=[sys.executable,'-m','scenario_agent.oracle_pilot.worker','--root',str(ctx.root),'--state-dir',str(ctx.state),'--review-dir',str(ctx.review),'--query-id',q['query_id'],'--attempt-dir',str(folder)]
        atomic(folder/'phase.json',dict(phase='BUILDING'))
        with (folder/'worker_stdout.log').open('wb') as stdout:
            options=dict(cwd=ctx.root,stdout=stdout,stderr=subprocess.STDOUT)
            if sys.platform=='win32':options['creationflags']=subprocess.CREATE_NO_WINDOW
            env=__import__('os').environ.copy();env['PYTHONPATH']=str(ctx.root/'src');options['env']=env
            child=subprocess.Popen(args,**options);start=previous=time.monotonic();non_solver=0.0;peak=0
            try:
                while child.poll() is None:
                    ctx.require_authorized(q['query_id'])
                    now=time.monotonic();phase=load(folder/'phase.json')['phase']
                    if phase!='SOLVING':non_solver+=now-previous
                    previous=now
                    rss=psutil.Process(child.pid).memory_info().rss;peak=max(peak,rss)
                    check(rss<=6e9,'Python process RSS guard exceeded')
                    check(non_solver<=60 and now-start<=240,'Build/certification or wall-time guard exceeded')
                    time.sleep(.25)
                check(child.returncode==0,'Worker failed; inspect retained stdout/log')
                packet=load(folder/'packet.json');packet['peak_RSS_bytes']=peak;packet['wall_seconds']=time.monotonic()-start
                return packet
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:child.wait(timeout=5)
                    except subprocess.TimeoutExpired:child.kill();child.wait()

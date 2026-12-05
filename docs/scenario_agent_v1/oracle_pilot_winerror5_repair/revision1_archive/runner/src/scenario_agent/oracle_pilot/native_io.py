"""ASCII native file paths; close Gurobi, copy, verify, then remove only our staging file."""
from contextlib import contextmanager
from pathlib import Path
import os,shutil
from .contract import atomic
from ..diagnostics.intervention_aligned import check,digest

STAGING_ROOT=Path('D:/gurobi_pilot_logs')
VERSION='ascii-native-io-v1'


class InfrastructureError(RuntimeError):pass


def reserve(run_id,query_id,attempt_id,root=None):
    root=Path(root or STAGING_ROOT).resolve();root.mkdir(parents=True,exist_ok=True)
    parts=(run_id,query_id,attempt_id)
    check(all(p and p.isascii() and set(p)<=set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_') for p in parts),'Unsafe staging identity')
    path=root/('_'.join(parts)+'.log')
    check(str(path).isascii() and len(str(path))<240,'Native staging path must be short ASCII')
    # Exclusive reservation forbids appending to another query's log.
    with path.open('xb'):pass
    return path


def archive_and_remove(source,destination,staging_root=None):
    source=Path(source).resolve();destination=Path(destination).resolve()
    root=Path(staging_root or STAGING_ROOT).resolve()
    check(source.parent==root and source.is_file(),'Staging source escaped its verified root')
    destination.parent.mkdir(parents=True,exist_ok=True)
    check(not destination.exists(),'Refuse overwrite of native artifact archive')
    h=digest(source)
    try:
        shutil.copyfile(source,destination)
        check(digest(source)==h==digest(destination),'Native artifact SHA256 mismatch')
        # Verify the exact absolute target again; no recursive deletion or directory cleanup.
        check(source.resolve().parent==root,'Staging deletion escaped verified root')
        os.remove(source)
    except Exception as e:
        raise InfrastructureError(f'ARCHIVE_FAILED: source retained if available: {source}; {e}') from e
    return dict(temporary_path=str(source),destination=str(destination),sha256=h,
                sha256_verified=True,temporary_removed=True,gurobi_closed_before_archive=True)


@contextmanager
def staged_outputs(ctx,q,folder):
    grant=ctx.require_authorized(q['query_id'])
    run_id=grant['authorization_id'].removeprefix('authorization-').removesuffix('.json')
    log=reserve(run_id,q['query_id'],folder.name);mps=log.with_suffix('.mps')
    check(not mps.exists(),'Model export staging collision')
    atomic(folder/'native_io_intent.json',dict(version=VERSION,run_id=run_id,query_id=q['query_id'],attempt_id=folder.name,
        staging_log=str(log),staging_model_export=str(mps),archive_directory=str(folder)))
    try:yield dict(log=log,model=mps)
    finally:
        # The caller nests Env/Model inside this context: both are closed before this point.
        receipts={}
        for key,source,name in (('model',mps,'model.mps'),('log',log,'solver.log')):
            if source.exists():receipts[key]=archive_and_remove(source,folder/name)
        atomic(folder/'native_io_archive.json',dict(version=VERSION,artifacts=receipts))

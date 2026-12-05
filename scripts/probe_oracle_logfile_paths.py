"""Real Gurobi file-I/O probes, never optimize; archive evidence then remove staging files."""
from pathlib import Path
import contextlib,io,json,os,shutil,sys,uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.contract import Context,atomic,load
from scenario_agent.diagnostics.intervention_aligned import digest,check,write_csv


def main():
    root=Path(__file__).resolve().parents[1];ctx=Context(root);ctx.verify_review()
    out=root/'docs/scenario_agent_v1/oracle_pilot_infrastructure_repair'
    check(not out.exists(),'Refuse overwrite of repair/probe evidence');out.mkdir(parents=True)
    atomic(out/'parent_runtime_binding.json',ctx.binding)
    archive=[]
    for rel,h in ctx.binding['runner_sha256'].items():
        dest=out/'original_runner'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/rel,dest)
        check(digest(dest)==h,'Original runner archive changed');archive.append(dict(original_path=rel,archived_path=str(dest.relative_to(root)),sha256=h))
    write_csv(out/'original_runner_archive_manifest.csv',archive)
    protected={p for folder in ('docs/scenario_agent_v1/oracle_pilot_protocol','docs/scenario_agent_v1/oracle_pilot_preflight_review',
        'docs/scenario_agent_v1/oracle_pilot_execution','experiments/scenario_agent_v1/oracle_pilot_v11',
        'experiments/scenario_agent_v1/data','experiments/scenario_agent_v1/training/v1','src/prefab_v3','src/prefab_v25')
        for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    atomic(out/'protected_files_before_repair.json',{str(p.relative_to(root)):digest(p) for p in sorted(protected)})
    previous=load(root/'docs/scenario_agent_v1/oracle_pilot_execution/execution_audit.json')
    old=root/previous['failure']['worker_stdout_file'];original=old.parent/'solver.log'
    check(not original.exists(),'Original log already exists; refuse to overwrite')
    run=uuid.uuid4().hex;stage=Path('D:/gurobi_pilot_logs');stage.mkdir(parents=True,exist_ok=True)
    baseline=[str(p) for p in stage.iterdir()]
    evidence=out/'probes';evidence.mkdir()
    python_checks=[]
    for label,path in [('original',original),('ASCII',stage/(run+'_python.log'))]:
        with path.open('x',encoding='utf-8') as f:f.write('Python ordinary file write probe\n');f.flush();os.fsync(f.fileno())
        dest=evidence/(label+'_python.log');shutil.copyfile(path,dest);check(digest(path)==digest(dest),'Python copy SHA mismatch');os.remove(path)
        python_checks.append(dict(label=label,path=str(path),parent_exists=path.parent.is_dir(),writable=True,exclusive_create_success=True,archive_sha256=digest(dest)))
    import gurobipy as gp
    probes=[];initializations=0
    def probe(label,path,relative=False,before_start=False,export=False):
        nonlocal initializations
        absolute=path.resolve();capture=io.StringIO();old_cwd=Path.cwd()
        row=dict(label=label,LogFile=str(path.name if relative else path),absolute_path=str(absolute),path_length=len(str(absolute)),
            path_string_is_ascii=(path.name if relative else str(path)).isascii(),parent_exists=absolute.parent.is_dir(),
            cwd=str(absolute.parent if relative else old_cwd),env_started=False,model_created=False,optimize_calls=0,
            LogFile_before_Env_start=before_start,OutputFlag=1,LogToConsole=0,export_empty_model_probe=export)
        try:
            if relative:os.chdir(absolute.parent)
            with contextlib.redirect_stdout(capture),contextlib.redirect_stderr(capture):
                with gp.Env(empty=True) as env:
                    initializations+=1;env.setParam('OutputFlag',1);env.setParam('LogToConsole',0)
                    env.setParam('SoftMemLimit',3.0);env.setParam('MemLimit',4.0)
                    if before_start:env.setParam('LogFile',row['LogFile'])
                    env.start();row['env_started']=True
                    with gp.Model('file_io_probe_no_optimization',env=env) as model:
                        row['model_created']=True
                        if not before_start:model.Params.LogFile=row['LogFile']
                        model.message('FILE_IO_PROBE_NO_OPTIMIZE')
                        if export:model.write(str(absolute.with_suffix('.mps')))
            row['status']='PASS' if absolute.exists() and absolute.stat().st_size>0 else 'FAIL_NO_LOG_BYTES'
        except Exception as e:row.update(status='FAIL',error_type=type(e).__name__,error_code=getattr(e,'errno',None),error=str(e))
        finally:
            os.chdir(old_cwd)
            (evidence/(label+'_stdout.txt')).write_text(capture.getvalue(),encoding='utf-8')
            for p in (absolute,absolute.with_suffix('.mps')):
                if p.exists():
                    dest=evidence/(label+p.suffix);shutil.copyfile(p,dest);check(digest(p)==digest(dest),'Probe archive SHA mismatch')
                    os.remove(p);row['archive'+p.suffix]=str(dest.relative_to(root))
                    row['archive_sha256'+p.suffix]=digest(dest)
        probes.append(row)
    probe('A_original_absolute',original)
    probe('B_short_ASCII_absolute',stage/(run+'_b.log'))
    probe('C_original_directory_relative',original.parent/(run+'_relative.log'),relative=True)
    probe('D_ASCII_before_env_start',stage/(run+'_d.log'),before_start=True)
    # Same-length ASCII vs non-ASCII strings in the same short directory isolate encoding from length/ACL.
    probe('E_short_nonASCII',stage/('中'+run+'.log'))
    probe('F_same_length_ASCII',stage/('a'+run+'.log'))
    # Export uses the same native filename boundary; empty model, no pilot variables and no optimization.
    probe('G_original_MPS_export',original.parent/(run+'_export.log'),relative=True,export=True)
    probe('H_ASCII_MPS_export',stage/(run+'_h.log'),before_start=True,export=True)
    result=dict(gurobi_version='.'.join(map(str,gp.gurobi.version())),python_checks=python_checks,probes=probes,
        Gurobi_environment_initialization_attempts=initializations,Gurobi_environment_initialization_successes=sum(p['env_started'] for p in probes),
        logfile_probe_count=len(probes),formal_oracle_optimize_calls=0,optimize_calls=0,ML_fits=0,
        staging_files_before=baseline,staging_files_after=[str(p) for p in stage.iterdir()],original_failed_log_still_absent=not original.exists())
    atomic(out/'logfile_probe_results.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()

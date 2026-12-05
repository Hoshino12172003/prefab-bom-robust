"""Archive current runner identity and re-certify existing cells without optimization."""
from pathlib import Path
import json,sys,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.contract import Context,atomic,load,fingerprint
from scenario_agent.oracle_pilot.engine import cell_state
from scenario_agent.diagnostics.intervention_aligned import check,digest,write_csv

root=Path(__file__).resolve().parents[1];c=Context(root);c.verify_review()
out=root/'docs/scenario_agent_v1/oracle_pilot_winerror5_repair';check(not out.exists(),'Refuse overwrite');out.mkdir()
atomic(out/'parent_runtime_binding.json',c.binding)
manifest=[]
for rel,h in c.binding['runner_sha256'].items():
    dest=out/'original_runner'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/rel,dest)
    check(digest(dest)==h,'Original code copy mismatch');manifest.append(dict(path=rel,archived_path=str(dest.relative_to(root)),sha256=h))
write_csv(out/'original_runner_archive_manifest.csv',manifest)
registry={};audit=[]
for q in c.queries:
    state=cell_state(c,q);path=c.state/'cells'/(q['query_id']+'.json')
    if not path.exists():continue
    raw=load(path);r=raw['result'];cert=state['state']=='CERTIFIED'
    registry[q['query_id']]=dict(checkpoint_path=str(path.relative_to(root)),checkpoint_sha256=digest(path),result_sha256=fingerprint(r),
        query_signature=r['query_signature'],certificate_valid=cert,infrastructure_before_optimize=False)
    if not cert:
        check(q['policy_id']=='K644_T' and q['scenario_id']=='R3_S25_D7_ABRUPT','Unexpected failed cell')
        folder=next((c.state/'attempts'/q['query_id'][-16:]).glob('*/packet.json')).parent
        check(load(folder/'phase.json')['phase']=='BUILDING','Failure was not before optimize')
        check(load(folder/'.62771c5cdf584197.tmp')['phase']=='SOLVING','Unexpected failed replace')
        registry[q['query_id']]['infrastructure_before_optimize']=True
        dest=out/'failed_checkpoint_original.json';shutil.copyfile(path,dest)
        registry[q['query_id']]['archived_checkpoint']=str(dest.relative_to(root))
    audit.append(dict(query_id=q['query_id'],policy_id=q['policy_id'],scenario_id=q['scenario_id'],certified=cert,
        Q_exact=r.get('Q_exact'),checkpoint_sha256=digest(path),query_signature=r['query_signature'],
        objective=r.get('packet',{}).get('ObjVal'),bound=r.get('packet',{}).get('ObjBound'),
        status=r.get('packet',{}).get('status'),exact_matrix_residual=r.get('exact_matrix_residual'),
        origin='HISTORICAL_REUSE' if q['cell_status']=='REUSE_CERTIFIED' else 'NEW_ORACLE'))
check(sum(v['certificate_valid'] for v in registry.values())==61 and len(registry)==62,'Baseline counts mismatch')
atomic(out/'checkpoint_registry.json',registry);write_csv(out/'certified_cells_before.csv',audit)
protected={p for folder in ('experiments/scenario_agent_v1/data','experiments/scenario_agent_v1/training/v1','src/prefab_v3','src/prefab_v25',
    'experiments/scenario_agent_v1/oracle_pilot_v11','experiments/scenario_agent_v1/oracle_pilot_v11_repaired',
    'docs/scenario_agent_v1/oracle_pilot_protocol','docs/scenario_agent_v1/oracle_pilot_infrastructure_repair') for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
atomic(out/'protected_files_before.json',{str(p.relative_to(root)):digest(p) for p in sorted(protected)})
print('BASELINE: 61 certified cells revalidated; failed checkpoint and parent runner archived; optimize calls=0')

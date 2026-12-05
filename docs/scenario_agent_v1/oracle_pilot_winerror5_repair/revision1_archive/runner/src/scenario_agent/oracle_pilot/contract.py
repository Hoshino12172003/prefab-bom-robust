"""Independent frozen-input verification and explicit, separate operator grants."""
from fractions import Fraction as F
from hashlib import sha256
import json,os,re,uuid
from pathlib import Path

from ..diagnostics.intervention_aligned import read,digest,check

PROTOCOL='docs/scenario_agent_v1/oracle_pilot_protocol'
REVIEW='docs/scenario_agent_v1/oracle_pilot_winerror5_repair'
STATE='experiments/scenario_agent_v1/oracle_pilot_v11_repaired'
LEGACY_STATE='experiments/scenario_agent_v1/oracle_pilot_v11'


def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def fingerprint(v):return sha256(canonical(v).encode()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))


def atomic(p,v):
    from .atomic_io import atomic_json
    atomic_json(p,v)


def verify_protocol(root):
    root=Path(root).resolve();folder=root/PROTOCOL
    for r in read(folder/'sha256_manifest.csv'):check(digest(folder/r['path'])==r['sha256'],'Frozen protocol SHA mismatch: '+r['path'])
    audit=load(folder/'audit.json')
    for name,h in audit['protocol_core_sha256'].items():check(digest(folder/name)==h,'Frozen core mismatch')
    check('oracle-pilot-v11-'+fingerprint(audit['protocol_core_sha256'])==audit['protocol_id'],'Protocol identity mismatch')
    check(load(folder/'execution_authorization.json')['execution_authorized'] is False,'Original frozen authorization changed')
    for rel,h in audit['source_sha256'].items():check(digest(root/rel)==h,'Frozen historical/source hash mismatch: '+rel)
    policies=read(folder/'frozen_policy_manifest.csv');risks=read(folder/'frozen_risk_catalog.csv');queries=read(folder/'frozen_oracle_query_manifest.csv')
    pp={p['policy_id']:p for p in policies};rr={r['effective_rhs_id']:r for r in risks}
    check(len(pp)==14 and len(rr)==7 and len(queries)==98,'Frozen dimensions mismatch')
    for p in policies:
        x=json.loads(p['fixed_policy']);costs=list(map(F,json.loads(p['costs_json'])))
        check(x==[int(p['x_'+k]) for k in 'CTO'] and all(type(v) is int and v>=0 for v in x),'Policy identity mismatch')
        spend=sum(c*v for c,v in zip(costs,x))
        check(spend==F(p['investment']) and spend<=F(p['budget']),'Policy budget mismatch')
    # Re-derive RHS from original static data, not scenario names.
    from ..portable import portable_replay_root
    from ..v3_feature_extractor import load_standardized_v3
    from ..v3_feature_extractor.scenario_features import signature,rhs_hash
    grid=load(root/'artifacts/v3_phase32p_20261111_224834/frozen_policy_grid.json')
    with portable_replay_root(root) as replay:
        net=load_standardized_v3(replay,replay/'experiments/scenario_agent_v1/data/v3')
        nominal={('receipt',*k):v for k,v in net.opening.items()}
        for arc in net.base.network.arcs:
            nominal.update({('capacity',*arc.key,t):v for t,v in arc.capacity.items()})
        for r in risks:
            e=grid['scenarios'][r['scenario_id']]
            check(e['recovery']==0,'Unexpected recovery')
            changes=signature(net,tuple(tuple(v) for v in e['events']))
            check(rhs_hash(changes)==r['effective_rhs_id'],'Risk physical RHS mismatch')
            details=json.loads(r['nominal_and_disrupted_rhs_json'])
            check([(tuple(v['key']),v['disrupted']) for v in details]==list(changes),'Frozen RHS values mismatch')
            check(all(v['nominal']==nominal[tuple(v['key'])] and v['reduction']==v['nominal']-v['disrupted'] for v in details),'Nominal RHS mismatch')
            check(json.loads(r['effective_periods'])==sorted({k[-1] for k,v in changes}),'Effective periods mismatch')
            if r['scenario_id']!='NR':check(len(e['events'])==1 and e['events'][0][1:3]==[64,7] and F(e['events'][0][3]) in (F(1,4),F(3,4)),'Risk parameter mismatch')
    pairs={(q['policy_id'],q['effective_rhs_id']) for q in queries}
    check(pairs=={(p,r) for p in pp for r in rr} and len({q['query_id'] for q in queries})==98,'Duplicate/missing queries')
    check(len({q['query_id'][-16:] for q in queries})==98,'Short storage key collision')
    solver=load(folder/'frozen_solver_protocol.json')
    expected={'version':'13.0.1','Threads':1,'Seed':20261110,'MIPGap':0,'MIPGapAbs':0,'FeasibilityTol':1e-9,'IntFeasTol':1e-9,'OptimalityTol':1e-9,'TimeLimit':180,'SoftMemLimit':3.0,'MemLimit':4.0,'concurrent_workers':1,'automatic_retries':0}
    check(solver['parameters']==expected,'Solver parameters changed')
    feature=load(root/'experiments/scenario_agent_v1/data/v3/feature_manifest_v3.json')
    identity=dict(xlsb=feature['source_xlsb_sha256'],sources=feature['pinned_sources'],initial_state='historical_t60',periods=[61,74],objective='V3_on_time_count')
    check('v3-fixed-recourse-'+sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()==solver['target_model_instance_id'],'Reconstructed instance identity mismatch')
    check(read(folder/'policy_rhs_coverage_matrix.csv')==queries,'Coverage matrix differs from query manifest')
    check(read(folder/'nominal_reference_audit.csv')==[q for q in queries if q['is_nominal']=='True'],'Nominal reference mapping mismatch')
    histories=read(folder/'historical_label_reuse_audit.csv')
    for q in queries:
        p=pp[q['policy_id']]
        check(json.loads(q['fixed_policy'])==json.loads(p['fixed_policy']) and q['model_instance_id']==solver['target_model_instance_id'] and q['objective_version']=='V3_on_time_count','Query identity mismatch')
        check(q['query_id']=='pilot-'+fingerprint([q['model_instance_id'],canonical(json.loads(q['fixed_policy'])),q['effective_rhs_id'],q['objective_version']]),'Query ID changed')
        if q['cell_status']=='REUSE_CERTIFIED':
            witnesses=[r for r in histories if r['policy_id']==q['policy_id'] and r['scenario_id']==q['scenario_id'] and r['reuse_status']=='REUSE_CERTIFIED' and r['source_file']==q['reuse_source_file'] and r['source_pointer']==q['reuse_source_pointer']]
            check(bool(witnesses),'Missing reuse provenance')
            w=witnesses[0];check(w['model_instance_id']==q['model_instance_id'] and w['objective_version']==q['objective_version'] and w['fixed_policy']==canonical(json.loads(q['fixed_policy'])) and w['effective_rhs_id']==q['effective_rhs_id'],'Reuse instance mismatch')
            d=load(root/q['reuse_source_file']);_,_,idx=q['reuse_source_pointer'].split('/');c=d['solver_calls'][int(idx)]
            Q=int(q['Q_reused']);check(c['status']==2 and c['objective']==c['bound']==Q and c['gap']==0 and c['residual']<=1e-7 and c['integers']==75810,'Reuse exact certificate mismatch')
            stem=Path(c['log']).stem
            if stem.startswith('verify_'):old_policy=d['policy'];name=stem[7:]
            else:
                tag=re.fullmatch(r'oracle_(\d+)_(.+)',stem);check(tag is not None,'Unknown original Oracle log')
                old_policy=next(it['policy'] for it in d['iterations'] if it['iteration']==int(tag[1]));name=tag[2]
            check(old_policy==json.loads(q['fixed_policy']),'Reuse original policy mismatch')
            old_profile=grid['scenarios'][name]
            check(old_profile['recovery']==0 and rhs_hash(signature(net,tuple(tuple(v) for v in old_profile['events'])))==q['effective_rhs_id'],'Reuse original physical RHS mismatch')
            text=(root/q['reuse_log']).read_text(encoding='utf-8',errors='replace');m=re.findall(r'Best objective ([\deE+.\-]+), best bound ([\deE+.\-]+), gap ([\d.]+)%',text)
            check(m and F(m[-1][0])==Q and F(m[-1][1])==Q and F(m[-1][2])==0,'Reuse log mismatch')
        else:
            check(q['Q_reused']=='' and q['execution_action']=='NEW_EXACT_SOLVE','Blocked reuse leaked into result')
            if q['cell_status']=='COMPATIBILITY_BLOCKED':
                old=[r for r in histories if r['policy_id']==q['policy_id'] and r['scenario_id']==q['scenario_id'] and r['reuse_status']=='COMPATIBILITY_BLOCKED']
                check(q['is_nominal']=='True' and old and all(r['model_instance_id']!=q['model_instance_id'] for r in old),'Incorrect instance-based NR rejection')
    # Selection reconstructs the predeclared design, never consults Q to choose rows.
    for p in policies:
        support=p['support'];budget=F(int(p['K']))*F(27,19);costs=(F(1),F(27,19),F(297,190))
        check(F(p['budget'])==budget and json.loads(p['fixed_policy'])==[int(budget/len(support)/costs[i]) if k in support else 0 for i,k in enumerate('CTO')],'Policy selection differs from frozen budget/support rule')
    counts=dict(planned_matrix_cells=98,certified_historical_reuse=sum(q['cell_status']=='REUSE_CERTIFIED' for q in queries),
        new_risk_oracle_queries=sum(q['planned_new_oracle']=='True' and q['is_nominal']=='False' for q in queries),
        new_nominal_oracle_queries=sum(q['planned_new_oracle']=='True' and q['is_nominal']=='True' for q in queries),
        total_new_oracle_queries=sum(q['planned_new_oracle']=='True' for q in queries),duplicate_pending_queries=0,unresolved_manifest_cells=0,solver_calls=0,ML_fits=0)
    check([counts[k] for k in ('certified_historical_reuse','new_risk_oracle_queries','new_nominal_oracle_queries','total_new_oracle_queries')]==[7,79,12,91],'Frozen count mismatch')
    check(sum(q['cell_status']=='COMPATIBILITY_BLOCKED' for q in queries)==6,'Blocked NR count mismatch')
    check(len([q for q in queries if q['is_nominal']=='True'])==14,'Missing nominal slots')
    return audit,queries,solver,counts


def runtime_binding(root,audit):
    root=Path(root);paths=sorted(Path(__file__).parent.glob('*.py'))
    paths+=[root/'scripts/run_scenario_agent_oracle_pilot.py',root/'requirements_oracle_pilot.txt',root/'tests/test_oracle_pilot_preflight.py',root/'tests/test_oracle_pilot_native_io.py']
    paths += [root/'scripts/run_repaired_pilot_first_three.py',root/'scripts/supervise_frozen_oracle_pilot.py',root/'scripts/review_oracle_infrastructure_repair.py']
    paths += [root/'tests/test_oracle_pilot_atomic_io.py',root/'scripts/review_winerror5_repair.py']
    return dict(protocol_id=audit['protocol_id'],protocol_audit_sha256=digest(root/PROTOCOL/'audit.json'),
                protocol_manifest_sha256=digest(root/PROTOCOL/'sha256_manifest.csv'),runner_sha256={str(p.relative_to(root)):digest(p) for p in paths})


class Context:
    def __init__(self,root,state=None,review=None):
        self.root=Path(root).resolve();self.state=Path(state).resolve() if state else self.root/STATE
        check(self.state!=(self.root/LEGACY_STATE).resolve(),'Legacy execution state is immutable; use the repaired state directory')
        self.review=Path(review).resolve() if review else self.root/REVIEW
        self.audit,self.queries,self.solver,self.counts=verify_protocol(self.root)
        self.by_id={q['query_id']:q for q in self.queries}
        self.binding=runtime_binding(self.root,self.audit)

    def verify_review(self):
        check(runtime_binding(self.root,self.audit)==self.binding,'Live runner/protocol identity changed')
        check(load(self.review/'runtime_binding.json')==self.binding,'Runner/preflight binding changed')
        for row in read(self.review/'sha256_manifest.csv'):check(digest(self.review/row['path'])==row['sha256'],'Preflight file hash changed')
        check(load(self.review/'preflight_audit.json')['INDEPENDENT_PREFLIGHT']=='PASS','Preflight is not PASS')

    def registered_parent_result(self,q,r):
        """Accept only exact immutable checkpoints independently audited in this repair."""
        registry_path=self.review/'checkpoint_registry.json'
        if not registry_path.exists():return None
        entry=load(registry_path).get(q['query_id'])
        if entry is None:return None
        path=self.root/entry['checkpoint_path']
        check(digest(path)==entry['checkpoint_sha256'] and fingerprint(r)==entry['result_sha256'] and r['query_signature']==entry['query_signature'],'Registered parent checkpoint changed')
        return entry

    def grant(self):
        self.verify_review()
        path=self.state/'authorization_current.json'
        check(path.is_file(),'EXECUTION_AUTHORIZED_FALSE')
        pointer=load(path);p=self.state/pointer['file']
        check(p.resolve().is_relative_to(self.state) and digest(p)==pointer['sha256'],'Authorization record hash mismatch')
        g=load(p)
        check(g['execution_authorized'] is True and g['binding']==self.binding,'EXECUTION_AUTHORIZED_FALSE_OR_STALE')
        return g

    def require_authorized(self,query_id=None):
        g=self.grant()
        if query_id:check(query_id in g['attempt_limits'],'Query not authorized')
        return g

    def authorize(self,confirmation,allow_retry_failed=False,query_limit=None,pending_only=False):
        self.verify_review();check(confirmation==self.audit['protocol_id'],'Explicit protocol confirmation required')
        from .engine import cell_state,attempts_dir
        limits={}
        eligible=[q for q in self.queries if q['execution_action']=='NEW_EXACT_SOLVE']
        if pending_only:eligible=[q for q in eligible if cell_state(self,q)['state']!='CERTIFIED']
        check(query_limit is None or type(query_limit) is int and 1<=query_limit<=len(eligible),'Invalid query scope')
        for q in eligible[:query_limit]:
            if q['execution_action']!='NEW_EXACT_SOLVE':continue
            s=cell_state(self,q);n=len(list(attempts_dir(self,q).glob('*/intent.json')))
            needs_attempt=s['state']=='PENDING_INFRASTRUCTURE_RECOVERY' or allow_retry_failed and s['state'] in ('FAILED','INTERRUPTED')
            limits[q['query_id']]=n+1 if needs_attempt else max(1,n)
        self._authorization(dict(execution_authorized=True,binding=self.binding,attempt_limits=limits,explicit_operator_confirmation=confirmation,query_limit=query_limit,pending_only=pending_only))

    def _authorization(self,record):
        from datetime import datetime,timezone
        import getpass
        record.update(recorded_at_UTC=datetime.now(timezone.utc).isoformat(),operator=getpass.getuser())
        ident='authorization-'+uuid.uuid4().hex+'.json';record['authorization_id']=ident
        atomic(self.state/ident,record);atomic(self.state/'authorization_current.json',dict(file=ident,sha256=digest(self.state/ident)))

    def revoke(self):
        self._authorization(dict(execution_authorized=False,binding=self.binding,attempt_limits={},reason='explicit operator revocation'))

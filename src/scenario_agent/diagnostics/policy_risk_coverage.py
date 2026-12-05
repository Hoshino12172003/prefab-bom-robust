"""Restore archived fixed-policy MILP certificates; never import a solver or estimator."""
from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import combinations
import argparse
import json
from pathlib import Path
import re
import runpy

import numpy as np
from scipy.stats import kendalltau

from .intervention_aligned import check,read,digest,write_json,write_csv,classify
from ..portable import portable_replay_root
from ..v3_feature_extractor import load_standardized_v3
from ..v3_feature_extractor.scenario_features import signature,rhs_hash

PHASE='artifacts/v3_phase31r_20261111_202237'
FAMILIES=('L1','L2','L3')
NAMES=('B_RECEIPT_1','B_PROD_4','B_SHIP_4')


def pair_diagnostic(a,b):
    counts=Counter();witnesses=[]
    for i,j in combinations(range(3),2):
        d=a[i]-a[j];e=b[i]-b[j]
        kind='strict_rank_reversal' if d*e<0 else 'tie_to_strict' if d==0 and e else 'strict_to_tie' if d and e==0 else 'unchanged_tie' if d==e==0 else 'unchanged_strict'
        counts[kind]+=1
        if kind=='strict_rank_reversal':witnesses.append(dict(scenario_i=NAMES[i],scenario_j=NAMES[j],Q_p_i=a[i],Q_p_j=a[j],Q_q_i=b[i],Q_q_j=b[j]))
    comparable=sum(a[i]!=a[j] and b[i]!=b[j] for i,j in combinations(range(3),2))
    wa={FAMILIES[i] for i,v in enumerate(a) if v==min(a)};wb={FAMILIES[i] for i,v in enumerate(b) if v==min(b)}
    tau=float(kendalltau(a,b,variant='b').statistic)
    return dict(kendall_tau_b=tau if np.isfinite(tau) else None,
        strict_reversal_count=counts['strict_rank_reversal'],comparable_pair_count=comparable,
        rank_reversal_rate=counts['strict_rank_reversal']/comparable if comparable else None,
        tie_to_strict=counts['tie_to_strict'],strict_to_tie=counts['strict_to_tie'],
        unchanged_strict=counts['unchanged_strict'],unchanged_tie=counts['unchanged_tie'],
        worst_set_change=wa!=wb,disjoint_worst_set_switch=not bool(wa&wb),worst_set_jaccard=len(wa&wb)/len(wa|wb)),witnesses


def run(root,output=None):
    root=Path(root).resolve();out=Path(output) if output else root/'docs/scenario_agent_v1/policy_risk_coverage_diagnostic'
    check(not out.exists(),'Refuse overwrite of diagnostic directory')
    protected=[p for base in (root/'experiments/scenario_agent_v1/data',root/'experiments/scenario_agent_v1/training/v1',root/'docs/scenario_agent_v1') for p in base.rglob('*') if p.is_file()]
    protected+=list((root/'src').glob('prefab*/**/*.py'))
    before={p:digest(p) for p in protected};sources={}
    def record(path):
        path=Path(path);sources[path.relative_to(root).as_posix()]=digest(path);return path
    phase=root/PHASE
    manifest={r['path']:r['sha256'] for r in read(record(phase/'sha256_manifest.csv'))}
    def certified(path):
        record(path);rel=path.relative_to(root).as_posix()
        check(rel in manifest and manifest[rel]==sources[rel],'Historical manifest conflict: '+rel)
        return path
    design=runpy.run_path(str(certified(phase/'design.py')))
    expected={pid:(k,tuple(p)) for k,pid,p in design['policies']()}
    check(len(expected)==20,'Expected 20 declared policies')
    scenarios={s.name:s for s in [*design['scenarios'](),*design['overlap_scenarios']()]}
    check(len(scenarios)==24,'Expected 21 core + 3 overlap scenarios')
    raw=read(certified(phase/'direct_fixed_raw.csv'));full=read(certified(phase/'fixed_policy_multi_bom_service_audit.csv'))
    check(len(raw)==420 and len(full)==480,'Expected 420 core and 60 extension records')
    indexed={(r['policy_id'],r['scenario_id']):r for r in full}
    check(len(indexed)==480 and len({r['policy_id'] for r in full})==20,'Duplicate/incomplete historical identities')
    for r in raw:
        v=indexed[r['policy_id'],r['scenario_id']]
        check(all(v[k]==value for k,value in r.items()),'Core and enriched CSV conflict')
    audit=json.loads(record(phase/'audit.json').read_text(encoding='utf-8'))
    feature=json.loads(record(root/'experiments/scenario_agent_v1/data/v3/feature_manifest_v3.json').read_text(encoding='utf-8'))
    code_compat={}
    for rel,h in audit['source_inputs']['code_sha256'].items():
        actual=digest(record(root/rel));check(actual==h,'Historical model source changed: '+rel);code_compat[rel]=h
        if rel in feature['pinned_sources']:check(feature['pinned_sources'][rel]==h,'V1/model source mismatch')
    check(audit['source_inputs']['source_xlsb_sha256']==feature['source_xlsb_sha256'],'XLSB mismatch')
    runner=record(phase/'run_matrix.py').read_text(encoding='utf-8')
    record(phase/'run_overlap.py')
    check('Weights(0,0,0,0,0)' in runner and 'reschedule=True' in runner and 'model.setObjective(on_time(block,BASE),GRB.MAXIMIZE)' in runner,'Objective/recourse contract mismatch')
    base_id='v3-fixed-history-'+__import__('hashlib').sha256(json.dumps(dict(code=code_compat,xlsb=feature['source_xlsb_sha256'],periods=list(range(61,75)),objective='V3_on_time_count',state='historical_t60',capital_domain='max_K1073'),sort_keys=True).encode()).hexdigest()
    with portable_replay_root(root) as replay:
        network=load_standardized_v3(replay,replay/'experiments/scenario_agent_v1/data/v3')
        risk={}
        for name,s in scenarios.items():
            events=tuple((e.resource,e.start,e.duration,str(e.severity)) for e in s.events)
            changes=signature(network,events);cls,resources,aligned,reason=classify(changes)
            risk[name]=dict(events=events,changes=changes,rhs=rhs_hash(changes),risk_class=cls)
        nominal={}
        for a in network.base.network.arcs:
            for t,v in a.capacity.items():nominal['capacity',a.origin,a.destination,t]=v
        nominal.update({('receipt',*k):v for k,v in network.opening.items()})
    policies=[];restored=[];run_tables={}
    for name in scenarios:
        table=read(certified(phase/'runs'/f'{name}.csv'));check(len(table)==20,'Scenario fixed-policy run incomplete')
        run_tables[name]={r['policy_id']:r for r in table}
    for pid,(k,p) in sorted(expected.items(),key=lambda v:(v[1][0],v[0])):
        cost=design['COSTS'];budget=k*cost[1];spend=sum(c*x for c,x in zip(cost,p))
        check(spend<=budget,'Budget infeasible')
        policies.append(dict(policy_id=pid,K=k,configuration=pid.rsplit('_',1)[1],actual_budget=str(budget),actual_spend=str(spend),
            x_C=p[0],x_T=p[1],x_O=p[2],budget_feasible=True,policy_domain_id=f'historical_capital_K{k}',model_instance_id=base_id,diagnostic_status='DIAGNOSTIC_ONLY'))
        for name in scenarios:
            r=indexed[pid,name];v=run_tables[name][pid]
            check(tuple(int(r['x_'+i]) for i in 'CTO')==p and F(r['budget'])==budget and F(r['spend'])==spend,'Policy/budget identity conflict')
            check(all(r[key]==value for key,value in v.items()),'Scenario run/raw result conflict')
            q=int(r['Q_direct'])
            check(r['status']=='OPTIMAL' and F(r['bound'])==q and F(r['gap'])==0 and float(r['solver_residual'])<=1e-7 and F(r['exact_matrix_residual'])==0,'Uncertified MILP result')
            check(int(r['integer_variables'])>=75810,'Not the full MILP')
            log=certified(phase/r['log']);text=log.read_text(encoding='utf-8',errors='replace')
            matches=re.findall(r'Best objective ([\deE+.\-]+), best bound ([\deE+.\-]+), gap ([\d.]+)%',text)
            check(matches and F(matches[-1][0])==q and F(matches[-1][1])==q and F(matches[-1][2])==0 and 'Optimal solution found' in text,'Log objective/bound certificate conflict')
            restored.append(dict(policy_id=pid,scenario_id=name,partition='CORE_420' if name in {s.name for s in design['scenarios']()} else 'OVERLAP_60',
                effective_rhs_id=risk[name]['rhs'],risk_class=risk[name]['risk_class'],model_instance_id=base_id,
                objective_version='V3_on_time_count',Q_exact=q,bound=q,gap=0,solver_status=r['status'],solver_residual=r['solver_residual'],
                exact_matrix_residual=r['exact_matrix_residual'],solver_seconds=r['seconds'],nodes=r['nodes'],
                policy_domain_id=f'historical_capital_K{k}',source_file=(phase/'fixed_policy_multi_bom_service_audit.csv').relative_to(root).as_posix(),
                source_row=full.index(r)+2,source_file_sha256=digest(phase/'fixed_policy_multi_bom_service_audit.csv'),
                log_file=log.relative_to(root).as_posix(),log_sha256=digest(log),certificate_scope='archived integer/matrix assertions plus hashed log; no new primal re-solve',diagnostic_status='DIAGNOSTIC_ONLY'))
    q={(r['policy_id'],r['scenario_id']):r['Q_exact'] for r in restored};matrix=[]
    v1prefix=root/'experiments/scenario_agent_v1/data/v3'
    contract=json.loads(record(v1prefix/'training_dataset_manifest.json').read_text(encoding='utf-8'))
    for rel,h in contract['outputs'].items():check(digest(record(root/rel))==h,'V1 frozen source mismatch')
    catalog={v['scenario_id']:v for v in read(record(v1prefix/'scenario_catalog_v3.csv'))}
    for name,s in risk.items():check(catalog[name]['effective_rhs_id']==s['rhs'],'Historical/V1 effective RHS mismatch')
    v1groups={g['group_key']:tuple(json.loads(g['policy_json'])) for g in read(record(v1prefix/'group_manifest_v1.csv'))}
    v1q={}
    for row in read(record(v1prefix/'y_labels_v1.csv')):
        check(row['objective_version']=='V3_on_time_count','V1 objective version mismatch')
        v1q[v1groups[row['group_key']],row['effective_rhs_id']]=int(row['Q_exact'])
    overlap=set()
    for row in restored:
        key=expected[row['policy_id']][1],row['effective_rhs_id']
        if key in v1q:
            check(v1q[key]==row['Q_exact'],'Historical/V1 overlapping exact Q conflict')
            overlap.add(key)
    for p in policies:
        pid=p['policy_id'];values=[q[pid,n] for n in NAMES];worst=[f for f,v in zip(FAMILIES,values) if v==min(values)]
        ranks={v:i+1 for i,v in enumerate(sorted(set(values)))}
        row=dict(p,Q_NR=q[pid,'NR'],**{'Q_'+f:v for f,v in zip(FAMILIES,values)},
            **{'Loss_'+f:q[pid,'NR']-v for f,v in zip(FAMILIES,values)},
            **{'demand_shortfall_'+f:28000-v for f,v in zip(FAMILIES,values)},
            worst_risk_family='|'.join(worst),worst_tie_set=json.dumps(worst),ranking_signature=json.dumps({f:ranks[v] for f,v in zip(FAMILIES,values)}))
        matrix.append(row)
    pairs=[];witness=[]
    for a,b in combinations(matrix,2):
        d,ws=pair_diagnostic([a['Q_'+f] for f in FAMILIES],[b['Q_'+f] for f in FAMILIES])
        groups=['ALL_190']
        if a['K']==b['K']:groups.append('SAME_BUDGET')
        if a['configuration']==b['configuration'] and a['K']!=b['K']:groups.append('SAME_CONFIGURATION_DIFFERENT_BUDGET')
        if (a['configuration']=='M') != (b['configuration']=='M'):groups.append('MIXED_VS_SINGLE')
        pairs.append(dict(policy_p=a['policy_id'],policy_q=b['policy_id'],K_p=a['K'],K_q=b['K'],config_p=a['configuration'],config_q=b['configuration'],
            **d,subgroups='|'.join(groups),diagnostic_status='DIAGNOSTIC_ONLY'))
        for w in ws:witness.append(dict(policy_p=a['policy_id'],policy_q=b['policy_id'],**w,
            source_p=indexed[a['policy_id'],w['scenario_i']]['log'],source_q=indexed[b['policy_id'],w['scenario_i']]['log'],diagnostic_status='DIAGNOSTIC_ONLY'))
    summaries=[]
    for group in ('SAME_BUDGET','SAME_CONFIGURATION_DIFFERENT_BUDGET','MIXED_VS_SINGLE','ALL_190'):
        rows=[r for r in pairs if group in r['subgroups'].split('|')];tau=[r['kendall_tau_b'] for r in rows if r['kendall_tau_b'] is not None]
        summaries.append(dict(subgroup=group,policy_pairs=len(rows),pairs_with_strict_reversal=sum(r['strict_reversal_count']>0 for r in rows),
            strict_reversal_count=sum(r['strict_reversal_count'] for r in rows),comparable_pair_count=sum(r['comparable_pair_count'] for r in rows),
            tie_to_strict=sum(r['tie_to_strict'] for r in rows),strict_to_tie=sum(r['strict_to_tie'] for r in rows),
            worst_set_changes=sum(r['worst_set_change'] for r in rows),disjoint_switches=sum(r['disjoint_worst_set_switch'] for r in rows),
            family_switch_frequency=sum(r['worst_set_change'] for r in rows)/len(rows),mean_tau_b=float(np.mean(tau)) if tau else None,
            mean_worst_jaccard=float(np.mean([r['worst_set_jaccard'] for r in rows])),diagnostic_status='DIAGNOSTIC_ONLY'))
    responses=[]
    for form in 'CTOM':
        ordered=[r for r in matrix if r['configuration']==form]
        for i,row in enumerate(ordered):
            for f in FAMILIES:
                previous=ordered[i-1] if i else None
                same=[r['Q_'+f] for r in matrix if r['K']==row['K']]
                responses.append(dict(policy_id=row['policy_id'],configuration=form,K=row['K'],risk_family=f,Q_NR=row['Q_NR'],Q_exact=row['Q_'+f],
                    actual_disruption_loss=row['Loss_'+f],zero_service_loss=row['Loss_'+f]==0,
                    delta_Q_from_previous_budget=row['Q_'+f]-previous['Q_'+f] if previous else None,
                    adjacent_Q_plateau=previous is not None and row['Q_'+f]==previous['Q_'+f],same_budget_max_service_difference=max(same)-min(same),
                    mechanism='ZERO_LOSS_CAUSE_NOT_IDENTIFIED' if row['Loss_'+f]==0 else 'NONZERO_SERVICE_IMPACT',diagnostic_status='DIAGNOSTIC_ONLY'))
    parameters=[]
    for f,name in zip(FAMILIES,NAMES):
        s=risk[name];event=s['events'][0];changes=s['changes'];rows=[dict(parameter_key=list(key),nominal=nominal[tuple(key)],effective=v,loss=nominal[tuple(key)]-v) for key,v in changes]
        parameters.append(dict(risk_family=f,scenario_id=name,onset=event[1],duration=event[2],severity=event[3],recovery='ABRUPT',
            nominal_resource_days=str(event[2]*F(event[3])),changed_rows=len(changes),
            actual_affected_rhs_json=json.dumps(rows),zero_loss_policies=sum(m['Loss_'+f]==0 for m in matrix),
            inactive_all_budgets_configurations='|'.join(form for form in 'CTOM' if all(m['Loss_'+f]==0 for m in matrix if m['configuration']==form)),
            exposure_unit='resource-day intensity; receipt cells and Pack capacity retain separate physical units',diagnostic_status='DIAGNOSTIC_ONLY'))
    inventory,other=inventory_existing(root,record)
    result=dict(status='DIAGNOSTIC_ONLY',HISTORICAL_POLICY_RECOVERY='PASS',EXACT_LABEL_COMPATIBILITY='PASS',
        BATTERY_ONLY_POLICY_SENSITIVITY='INCONCLUSIVE',STRICT_RANK_REVERSAL_FOUND='YES' if witness else 'NO',
        WORST_SET_SWITCH_FOUND='YES' if any(p['worst_set_change'] for p in pairs) else 'NO',RISK_PARAMETER_COVERAGE='INSUFFICIENT',
        INACTIVE_RISK_SCENARIOS_FOUND='YES' if any(r['zero_service_loss'] for r in responses) else 'NO',
        EXISTING_LABEL_EXPANSION='CONDITIONAL',NEW_ORACLE_DATA_COLLECTION='CONDITIONAL',AGENT_RETRAINING='NO_GO_PENDING_PROTOCOL',
        compatibility_scope='PASS for archived V3 fixed-policy recourse labels; differing capital budgets explicitly recorded, no Master states or labels merged with V1',
        counts=dict(core=420,overlap=60,total=480,battery=60,nominal=20,policies=20,policy_pairs=190,witnesses=len(witness)),
        summaries=summaries,other_labels=other,protected_files=len(before),source_sha256=sources,
        model_instance_id=base_id,v1_reference_model_instance_id=feature['model_instance_id'],
        historical_scenario_rhs_crossmatches=len(risk),overlapping_v1_policy_rhs_exact_Q_matches=len(overlap),
        matrix_residual_evidence='historical exact_vector checks all integer constraint rows; archived residual=0; no independent primal matrix recomputation in this task',
        qualitative_rule='No preregistered strength thresholds exist; report INCONCLUSIVE plus raw pair counts, not an invented strong/weak cutoff',
        gurobi_calls=0,ml_model_fits=0,formal_ccg_modifications=0,existing_v1_modifications=0)
    out.mkdir(parents=True)
    for name,rows in [('historical_policy_manifest.csv',policies),('historical_exact_label_inventory.csv',restored),
                      ('battery_only_policy_scenario_matrix.csv',matrix),('policy_pair_rank_reversal.csv',pairs),
                      ('risk_family_switch_summary.csv',summaries),('buffer_response_diagnostic.csv',responses),
                      ('risk_parameter_coverage_audit.csv',parameters),('existing_oracle_label_inventory.csv',inventory)]:write_csv(out/name,rows)
    write_csv(out/'rank_reversal_witnesses.csv',witness,fields=list(witness[0]) if witness else ['policy_p','policy_q','scenario_i','scenario_j','Q_p_i','Q_p_j','Q_q_i','Q_q_j','diagnostic_status'])
    text=render(result,matrix,parameters,witness)
    (out/'policy_risk_coverage_diagnostic.md').write_text(text,encoding='utf-8')
    check(before=={p:digest(p) for p in before},'Protected V1 data/results/code modified')
    result['protected_sha256']={str(p.relative_to(root)):h for p,h in before.items()}
    result['implementation_sha256']=digest(Path(__file__));write_json(out/'audit.json',result)
    write_csv(out/'sha256_manifest.csv',[dict(path=p.name,sha256=digest(p),diagnostic_status='DIAGNOSTIC_ONLY') for p in sorted(out.iterdir()) if p.is_file()])
    return result


def inventory_existing(root,record):
    rows=[];phase=root/'artifacts/v3_phase32p_20261111_224834';p_manifest={r['path']:r['sha256'] for r in read(record(phase/'sha256_manifest.csv'))}
    profiles=json.loads(record(phase/'frozen_policy_grid.json').read_text(encoding='utf-8'))['scenarios']
    valid=0;groups=defaultdict(set);profile_policies=defaultdict(set)
    for path in sorted((phase/'runs').glob('*.json')):
        rel=path.relative_to(root).as_posix();record(path);check(p_manifest.get(rel)==digest(path),'Phase32P JSON hash conflict')
        d=json.loads(path.read_text(encoding='utf-8'));verified=d.get('verified',{});certified_values=0
        for name,Q in verified.items():
            calls=[c for c in d.get('solver_calls',[]) if c.get('log','').endswith('/verify_'+name+'.log')]
            if len(calls)==1 and calls[0].get('status')==2 and calls[0].get('objective')==calls[0].get('bound')==Q and calls[0].get('gap')==0 and calls[0].get('residual',1)<=1e-7:
                certified_values+=1
                profile_policies[name].add(tuple(d['policy']))
                # Candidate recovery grouping only; not promoted to new exact labels here.
                key=(tuple(d['policy']),tuple(d['case']['costs']),d['case']['budget'])
                if name in profiles and any(e[0] in ('B_RECEIPT','B_PROD','B_SHIP') for e in profiles[name]['events']):groups[key].add(name)
        valid+=certified_values
        rows.append(dict(source_file=rel,category='C_ENDOGENOUS_POLICY_VERIFICATION',row_count=len(verified),recoverable_exact_candidates=certified_values,
            policy_json=json.dumps(d.get('policy')),candidate_set_json=json.dumps(sorted(verified)),
            compatibility='own optimized policy only; do not reuse robust objective as Q of other policies; separate model/cost/budget/profile audit required',diagnostic_status='DIAGNOSTIC_ONLY'))
    # Search every V3 phase's root CSV/JSON; resource definitions and relaxed/analytic summaries remain separate.
    for folder in sorted((root/'artifacts').glob('v3_*')):
        for path in sorted(list(folder.glob('*.csv'))+list(folder.glob('*.json'))):
            if path.name=='sha256_manifest.csv':continue
            rel=path.relative_to(root).as_posix()
            if path.suffix=='.csv':
                data=read(path);columns=set(data[0]) if data else set();n=len(data)
            else:
                try:data=json.loads(path.read_text(encoding='utf-8-sig'))
                except (ValueError,UnicodeError):continue
                columns=set(data) if isinstance(data,dict) else set();n=len(data) if isinstance(data,list) else 1
            lower=path.name.lower()
            cat='D_RELAXATION_OR_ANALYTIC' if any(t in lower for t in ('lp_relax','scalar','prefix','reduction_check')) else \
                'A_FIXED_POLICY_MILP_TABLE' if {'Q_direct','policy_id','status'}<=columns else \
                'B_CCG_CALLS_OR_HISTORY' if {'oracle','iterations'}<=columns or {'records','iterations'}<=columns else \
                'C_ENDOGENOUS_OR_SUMMARY' if folder==phase and ('policy' in lower or 'objective' in columns) else 'E_DEFINITION_OR_UNCERTIFIED_SUMMARY'
            recoverable=480 if path.name=='fixed_policy_multi_bom_service_audit.csv' else 420 if path.name=='direct_fixed_raw.csv' else ''
            if cat=='B_CCG_CALLS_OR_HISTORY':
                calls=data.get('records',data.get('oracle',[]))
                recoverable=sum(str(v.get('evaluation',v.get('tag',''))).startswith('oracle_') and v.get('status') in (2,'OPTIMAL') for v in calls)
            rows.append(dict(source_file=rel,category=cat,row_count=n,recoverable_exact_candidates=recoverable,
                policy_json='',candidate_set_json='',compatibility='Inventory, not additive independent samples; raw certificates required before promotion; V3.3 not pooled',diagnostic_status='DIAGNOSTIC_ONLY'))
            record(path)
    effective=read(record(phase/'scenario_effective_profiles.csv'))
    check(p_manifest.get((phase/'scenario_effective_profiles.csv').relative_to(root).as_posix())==digest(phase/'scenario_effective_profiles.csv'),'Profile manifest conflict')
    for row in effective:
        name=row['scenario'];events=json.loads(row['raw_events'])
        rows.append(dict(source_file='artifacts/v3_phase32p_20261111_224834/scenario_effective_profiles.csv',
            category='E_PROFILE_WITH_LABEL_COVERAGE_METADATA',row_count=1,recoverable_exact_candidates='',policy_json='',candidate_set_json=json.dumps([name]),
            compatibility='Profile definition, not an additional solved label; policy coverage counted from certificate-matched endogenous verify records',
            profile_onset=json.dumps([e[1] for e in events]),profile_severity=json.dumps([e[3] for e in events]),
            profile_duration=json.dumps([e[2] for e in events]),profile_recovery=row['recovery_steps'],effective_rhs_id=row['effective_rhs_sha256'],
            distinct_verified_policies=len(profile_policies[name]),diagnostic_status='DIAGNOSTIC_ONLY'))
    extra=('profile_onset','profile_severity','profile_duration','profile_recovery','effective_rhs_id','distinct_verified_policies')
    rows=[dict(**{k:'' for k in extra},**r) if not any(k in r for k in extra) else r for r in rows]
    # Normalize column order for every CSV row, preserving the same schema.
    columns=list(rows[0]);rows=[{k:r.get(k,'') for k in columns} for r in rows]
    other=dict(phase32p_runs=len(list((phase/'runs').glob('*.json'))),phase32p_certificate_matched_verification_values=valid,
        maximum_battery_profiles_on_one_identical_policy_cost_budget=max(map(len,groups.values()),default=0),
        definition_profiles=len(profiles),candidate_recovery_groups=len(groups),
        warning='Counts may repeat the same policy/RHS across optimized cases and ablations; no complete cross-case family ranking group is certified here')
    return rows,other


def render(r,matrix,parameters,witness):
    text='# 历史固定政策恢复与风险排序翻转诊断\n\n全部产物：DIAGNOSTIC_ONLY；不是正式训练集。\n\n'
    for key in ('HISTORICAL_POLICY_RECOVERY','EXACT_LABEL_COMPATIBILITY','BATTERY_ONLY_POLICY_SENSITIVITY','STRICT_RANK_REVERSAL_FOUND','WORST_SET_SWITCH_FOUND','RISK_PARAMETER_COVERAGE','INACTIVE_RISK_SCENARIOS_FOUND','EXISTING_LABEL_EXPANSION','NEW_ORACLE_DATA_COLLECTION','AGENT_RETRAINING'):text+=f'- {key}: **{r[key]}**\n'
    text+='\n## 恢复与兼容性\n\n恢复420条核心+60条overlap，共480条；按design.policies声明核对20政策和分表全笛卡尔积。逐条核验budget/spend、OPTIMAL、Q=bound、gap=0、solver residual≤1e-7、exact matrix residual=0、运行分表和对应日志的最终objective/bound/gap，并核对原SHA清单。没有把LP、前缀递推或robust objective当作fixed-policy Q。\n\n'
    text+='静态模型源码、原始XLSB、历史t=60状态、61–74期、零成本权重recourse、reschedule和max on-time整数目标相容；新增historical model_instance_id显式区别V1实例ID。历史求解器stage-one采用最大K的资本域，逐行政策还满足各自K预算；固定x后资本上限冗余，固定recourse Q可比，但不能混用Master状态或不同预算可行域。兼容PASS仅限此历史固定政策recourse身份核验，尚未并入V1。精确矩阵残差是历史exact_vector逐约束断言及档案值，不宣称本次重新复算了完整primal矩阵。\n\n'
    text+=f"与V1再次交叉核验：{r['historical_scenario_rhs_crossmatches']}个历史场景的实际effective RHS均匹配；{r['overlapping_v1_policy_rhs_exact_Q_matches']}个重叠policy/RHS的精确Q逐项一致。不存在来源相同就直接认定目标一致的推断。\n\n"
    text+='## 20政策矩阵\n\n|policy|K|Q_NR|Q_L1|Q_L2|Q_L3|Loss L1/L2/L3|worst|\n|---|---:|---:|---:|---:|---:|---|---|\n'
    for m in matrix:text+=f"|{m['policy_id']}|{m['K']}|{m['Q_NR']}|{m['Q_L1']}|{m['Q_L2']}|{m['Q_L3']}|{m['Loss_L1']}/{m['Loss_L2']}/{m['Loss_L3']}|{m['worst_risk_family']}|\n"
    text+='\n实际损失=同政策NR-Q；服务缺口=28000-Q，两者分别保存。所有policy/budget/spend、tie set及dense ranking signature在矩阵CSV中。\n\n## 190组配对\n\n'
    text+='|分组|policy pairs|有strict reversal的配对|strict reversals|worst变化|disjoint切换|mean tau-b|\n|---|---:|---:|---:|---:|---:|---:|\n'
    for s in r['summaries']:text+=f"|{s['subgroup']}|{s['policy_pairs']}|{s['pairs_with_strict_reversal']}|{s['strict_reversal_count']}|{s['worst_set_changes']}|{s['disjoint_switches']}|{s['mean_tau_b']}|\n"
    text+='\n分组可重叠，不能将分组计数相加当独立样本。配对p/q方向按矩阵顺序固定，tie-to-strict与strict-to-tie随方向明确记录；strict inverse定义为两个Q差乘积<0。逆序率仅用两边都严格的场景对为分母；分母0时为NA，tau-b未定义也为NA。只有3候选，不使用Recall@3评价。无预先定义强弱阈值，因此定性敏感性标INCONCLUSIVE并报告原始数量，不能事后挑阈值支持Agent。\n\n'
    text+='每个翻转和四个Q值见rank_reversal_witnesses.csv；原始日志路径可经historical_exact_label_inventory.csv连接。\n\n'
    if witness:
        w=witness[0];text+=f"首个精确见证：{w['policy_p']} vs {w['policy_q']}，{w['scenario_i']}/{w['scenario_j']}的Q分别为({w['Q_p_i']},{w['Q_p_j']})和({w['Q_q_i']},{w['Q_q_j']})。其余见证全部保留，没有挑选删除。\n\n"
    text+='## 保护响应与风险参数\n\n'
    for p in parameters:text+=f"- {p['scenario_id']}：onset={p['onset']}，duration={p['duration']}，severity={p['severity']}，ABRUPT；{p['changed_rows']}条实际RHS变化；{p['zero_loss_policies']}/20政策服务损失为0；整个预算区间未激活配置={p['inactive_all_budgets_configurations'] or '无'}。\n"
    text+='\n风险参数并不等强：L1为t66一期、L2为t61四期、L3为t64四期；severity均1/2，时间、提前期和实际可损资源不同。receipt电芯与Pack产能不能按原始单位直接加和；CSV逐行保留nominal/effective及loss。不能据此判定三个风险族的一般危险程度。\n\n'
    text+='低中预算L2/L3大量Q=NR，说明在这些特定历史配置中没有服务影响；零损失不证明现实风险不重要。存量/能力余量、时点错位、BOM/运输提前期均是待验证解释，当前日志与服务汇总不能唯一归因。高C政策下L2逐步激活并出现相邻预算Q平台，L3也可激活；平台只指已观测相邻网格点，不能外推保护已经全局饱和。逐配置预算响应、同预算最大服务差异见buffer_response_diagnostic.csv；同K资本上限相同但整数spend略异，不宣称严格的等投入因果实验。\n\n'
    text+='## 其他历史标签资源\n\n'+json.dumps(r['other_labels'],ensure_ascii=False,indent=2)+'\n\n'
    text+='existing_oracle_label_inventory.csv扫描全部本地V3历史阶段根CSV/JSON，并逐个检查Phase32P运行JSON。A=固定政策完整MILP表；B=C&CG历史调用；C=内生优化政策的verify/汇总；D=LP/解析/简化递推；E=定义或未认证摘要。对于C只报告solver_calls中对应verify场景的objective/bound/gap/residual匹配规模，不把投影优化/robust最优目标作为其他policy的Q。多次case/ablation可能重复，数量不能直接相加。V3.3不同目标数据未混入。32P同一预算/cost/policy的多场景覆盖仅为候选恢复线索，尚未认证跨case完整排序组。\n\n'
    text+='## 六项问题与下一阶段\n\n1. 扩到20政策后存在真实strict reversal与worst family切换，见全部原始Q见证；上一阶段5政策没有观察到不等于模型永远无配置依赖。\n2. Mixed政策提供了新的配置与非零Q响应，但不能将增加政策多样性直接解释成增加rank reversal；M与Single的配对统计已单列，排序变化可能由Single高预算C端点驱动。\n3. 同预算形式与同形式跨预算都可能跨过翻转点；按两个重叠分组的原始数量报告，不据非正交网格宣称某因素有更大因果作用。\n4. 稳定排序部分与L2/L3未形成服务瓶颈一致，但具体吸收机制未识别；也不能排除当前三种固定时序/强度设计的作用。\n5. 现有数据足够支持继续做协议和标签恢复研究，不足以直接正式重训或证明ML超越Catalog。AGENT_RETRAINING=NO_GO_PENDING_PROTOCOL。\n6. 当前已有20政策含C/T/O/M，首要缺口转为风险参数的可比覆盖及跨case标签完整性；仍只有一个历史运营实例，运营环境泛化证据也缺。不能只加随机种子冒充独立环境。\n\n'
    text+='建议顺序：先恢复/认证32P已有参数覆盖与同policy完整目录；再预注册验证协议和标签身份。如果仍缺覆盖，新采集仅CONDITIONAL：按已有网格的低/中/高预算及四配置固定6政策{K215_C,K644_C,K1073_C,K644_T,K644_O,K644_M}，不按模型表现选择；三风险族×onset{61,64,66}×severity{1/4,1/2,3/4}×duration{1,4,7}×ABRUPT=81单类事件，另按预定severity=1/2、onset64、duration4构造3个两族+1个三族联合，及NR，共86候选；全域失效窗口超74者事前按统一合法性规则剔除。六政策上限516次recourse。先扣除可认证历史重复，再申请求解授权。参数轴来自已存在design/grid，不据排序挑对ML有利的事件。当前不承诺GRADUAL新实验，需另行核对恢复尾窗语义；派生运营实例需有来源依据，暂不擅改库存/产能以制造翻转。\n\n'
    seconds=[float(v['seconds']) for v in read(Path(__file__).resolve().parents[3]/PHASE/'direct_fixed_raw.csv')]
    text+=f"计算成本仅作规划：历史420条solver runtime中位数{float(np.median(seconds)):.3f}s、P90={float(np.quantile(seconds,.9)):.3f}s；516次按历史中位数线性估计{516*float(np.median(seconds))/60:.2f} solver-min，不含模型构建/验证，且更长风险可能显著更慢。沿用45秒单次上限则solver预算上限6.45小时，未实际运行。模型运行时间不能等同墙钟成本或C&CG提速。\n\n"
    text+='本次Gurobi calls=0、ML fits=0、正式C&CG修改=0、既有V1修改=0。审计只恢复历史证书，不自动提交或合并PR。即使翻转存在，也不证明机器学习超过Catalog-history或在线C&CG加速。\n'
    return text


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[3]);a=p.parse_args()
    print(json.dumps(run(a.root)['counts'],indent=2))

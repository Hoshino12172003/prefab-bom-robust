"""Frozen-protocol descriptive analysis; no optimization, fitting, or baseline refit."""
from pathlib import Path
from itertools import combinations
from collections import Counter,defaultdict
import json,sys,statistics,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.contract import Context,load,atomic,PROTOCOL
from scenario_agent.oracle_pilot.engine import cell_state
from scenario_agent.diagnostics.intervention_aligned import read,digest,check,write_csv
from scipy.stats import kendalltau

def main():
    root=Path(__file__).resolve().parents[1];c=Context(root);c.verify_review()
    out=root/'docs/scenario_agent_v1/oracle_pilot_complete37_results';data=c.state/'completed_results'
    check(not out.exists() and not data.exists(),'Refuse overwrite of final analysis')
    out.mkdir();data.mkdir()
    policies=read(root/PROTOCOL/'frozen_policy_manifest.csv');risks=read(root/PROTOCOL/'frozen_risk_catalog.csv')
    pp={p['policy_id']:p for p in policies};rr={r['scenario_id']:r for r in risks}
    names=[r['scenario_id'] for r in risks if r['scenario_id']!='NR'];matrix=[];resources=[];Q={}
    for q in c.queries:
        state=cell_state(c,q);r=state.get('result',{});p=r.get('packet',{})
        row={k:q[k] for k in ('query_id','policy_id','fixed_policy','scenario_id','effective_rhs_id','model_instance_id','objective_version')}
        row.update(state=state['state'],certificate_valid=r.get('certificate_valid',False),Q_exact=r.get('Q_exact'),
            origin='HISTORICAL_REUSE' if q['cell_status']=='REUSE_CERTIFIED' else 'NEW_ORACLE',
            checkpoint=str((c.state/'cells'/(q['query_id']+'.json')).relative_to(root)))
        matrix.append(row)
        if row['certificate_valid']:Q[q['policy_id'],q['scenario_id']]=r['Q_exact']
        resources.append(dict(query_id=q['query_id'],policy_id=q['policy_id'],scenario_id=q['scenario_id'],origin=row['origin'],
            solver_status=p.get('status'),runtime=p.get('Runtime'),wall_seconds=p.get('wall_seconds'),peak_RSS_bytes=p.get('peak_RSS_bytes'),
            objective=p.get('ObjVal'),bound=p.get('ObjBound'),gap=p.get('MIPGap'),nodes=p.get('NodeCount'),
            ConstrVio=p.get('ConstrVio'),BoundVio=p.get('BoundVio'),IntVio=p.get('IntVio'),
            exact_matrix_residual=r.get('exact_matrix_residual'),integer_residual=r.get('integer_residual')))
    check(len(matrix)==len({(r['policy_id'],r['effective_rhs_id']) for r in matrix})==98,'Matrix identity conflict')
    complete=[p['policy_id'] for p in policies if all((p['policy_id'],s) in Q for s in ['NR']+names)]
    activation=[];summaries=[];rankings=[];param_effect=[]
    for p in policies:
        pid=p['policy_id']
        for s in names:
            valid=(pid,s) in Q and (pid,'NR') in Q;loss=Q[pid,'NR']-Q[pid,s] if valid else None
            check(loss is None or loss>=0,'Nominal monotonicity failure; stop compatibility review')
            activation.append(dict(policy_id=pid,K=p['K'],support=p['support'],support_count=len(p['support']),scenario_id=s,
                family=rr[s]['risk_family'],severity=json.loads(rr[s]['severity'])[0],Q_exact=Q.get((pid,s)),Q_NR=Q.get((pid,'NR')),
                loss=loss,active=loss>0 if valid else None,valid_pair=valid))
        if pid not in complete:continue
        vals=sorted(Q[pid,s] for s in names);worst=[s for s in names if Q[pid,s]==vals[0]]
        rankings.append(dict(policy_id=pid,K=p['K'],support=p['support'],support_count=len(p['support']),investment=p['investment'],
            worst_set=json.dumps(worst),worst_families=json.dumps(sorted({rr[s]['risk_family'] for s in worst})),
            worst_Q=vals[0],worst_margin=vals[1]-vals[0],next_distinct_margin=next((v-vals[0] for v in vals if v>vals[0]),None)))
        for fam in ('L1','L2','L3'):
            ns=[s for s in names if rr[s]['risk_family']==fam];ns.sort(key=lambda s:float(__import__('fractions').Fraction(json.loads(rr[s]['severity'])[0])))
            param_effect.append(dict(policy_id=pid,family=fam,low_severity_Q=Q[pid,ns[0]],high_severity_Q=Q[pid,ns[1]],
                additional_loss_high_vs_low=Q[pid,ns[0]]-Q[pid,ns[1]]))
    for group_fields in [('family',),('family','severity'),('family','K'),('family','support'),('family','support_count')]:
        groups=defaultdict(list)
        for r in activation:groups[tuple(r[k] for k in group_fields)].append(r)
        for key,rows in groups.items():
            v=[r['loss'] for r in rows if r['valid_pair']]
            summaries.append(dict(group_fields=','.join(group_fields),group_values=json.dumps(key),planned=len(rows),valid=len(v),missing=len(rows)-len(v),
                zero=sum(x==0 for x in v),positive=sum(x>0 for x in v),negative=sum(x<0 for x in v),
                activation_rate=sum(x>0 for x in v)/len(v) if v else None,zero_rate=sum(x==0 for x in v)/len(v) if v else None,
                loss_min=min(v) if v else None,loss_max=max(v) if v else None,loss_mean=statistics.mean(v) if v else None,
                loss_median=statistics.median(v) if v else None))
    ranking={r['policy_id']:r for r in rankings};pairs=[];evidence=[];switches=[]
    scopes={'FULL_SIX':names,'S25':[s for s in names if '_S25_' in s],'S75':[s for s in names if '_S75_' in s]}
    for a,b in combinations(complete,2):
        for scope,ns in scopes.items():
            strict=reverse=tie_to_strict=strict_to_tie=0
            for s,t in combinations(ns,2):
                da=Q[a,s]-Q[a,t];db=Q[b,s]-Q[b,t]
                strict+=int(da!=0 and db!=0);reverse+=int(da*db<0);tie_to_strict+=int(da==0 and db!=0);strict_to_tie+=int(da!=0 and db==0)
                if da*db<0 or (da==0)!=(db==0):
                    evidence.append(dict(scope=scope,policy_a=a,policy_b=b,scenario_s=s,scenario_t=t,Q_a_s=Q[a,s],Q_a_t=Q[a,t],
                        Q_b_s=Q[b,s],Q_b_t=Q[b,t],event='STRICT_REVERSAL' if da*db<0 else 'TIE_TO_STRICT' if da==0 else 'STRICT_TO_TIE'))
            va=[Q[a,s] for s in ns];vb=[Q[b,s] for s in ns];tau=float(kendalltau(va,vb).statistic)
            wa={s for s in ns if Q[a,s]==min(va)};wb={s for s in ns if Q[b,s]==min(vb)}
            fa={rr[s]['risk_family'] for s in wa};fb={rr[s]['risk_family'] for s in wb}
            row=dict(scope=scope,policy_a=a,policy_b=b,K_a=pp[a]['K'],K_b=pp[b]['K'],same_K=pp[a]['K']==pp[b]['K'],
                support_a=pp[a]['support'],support_b=pp[b]['support'],support_count_a=len(pp[a]['support']),support_count_b=len(pp[b]['support']),
                investment_a=pp[a]['investment'],investment_b=pp[b]['investment'],tau_b=tau if math.isfinite(tau) else None,
                strictly_ordered_pairs_both=strict,strict_reversals=reverse,reversal_rate=reverse/strict if strict else None,
                tie_to_strict=tie_to_strict,strict_to_tie=strict_to_tie,worst_a=json.dumps(sorted(wa)),worst_b=json.dumps(sorted(wb)),
                worst_set_change=wa!=wb,disjoint_worst_switch=not bool(wa&wb),worst_Jaccard=len(wa&wb)/len(wa|wb),risk_family_set_change=fa!=fb)
            pairs.append(row)
            if wa!=wb:switches.append(row)
    baseline=read(root/PROTOCOL/'frozen_catalog_baseline.csv');catalog=[]
    for b in baseline:
        if b['recommended']!='True':continue
        pid=b['policy_id'];valid=pid in complete;worst=min(Q[pid,s] for s in names) if valid else None
        catalog.append(dict(policy_id=pid,K=pp[pid]['K'],support=pp[pid]['support'],recommended=b['scenario_id'],
            frozen_history_score=b['predicted_Q_from_history'],Q_recommendation=Q.get((pid,b['scenario_id'])),true_min_Q=worst,
            regret=Q[pid,b['scenario_id']]-worst if valid else None,is_worst=Q[pid,b['scenario_id']]==worst if valid else None,
            complete_policy=valid,baseline_recomputed=False))
    sensitivity=[]
    for scenario in names:
        values=[Q[p,scenario] for p in complete];losses=[Q[p,'NR']-Q[p,scenario] for p in complete]
        sensitivity.append(dict(scenario_id=scenario,complete_policies=len(values),Q_min=min(values) if values else None,Q_max=max(values) if values else None,
            Q_population_variance=statistics.pvariance(values) if values else None,loss_min=min(losses) if losses else None,loss_max=max(losses) if losses else None,
            loss_population_variance=statistics.pvariance(losses) if losses else None))
    coverage=[dict(policy_id=p['policy_id'],certified=sum((p['policy_id'],s) in Q for s in ['NR']+names),planned=7,complete=p['policy_id'] in complete,
        missing_scenarios=json.dumps([s for s in ['NR']+names if (p['policy_id'],s) not in Q])) for p in policies]
    excluded=[dict(policy_a=a['policy_id'],policy_b=b['policy_id'],reason='At least one frozen seven-cell policy incomplete') for a,b in combinations(policies,2) if a['policy_id'] not in complete or b['policy_id'] not in complete]
    # Audit the pre-frozen recommendation, never replace it with pilot-informed scores.
    case_policy='K644_C';case_rows=[b for b in baseline if b['policy_id']==case_policy]
    recommendation=next(b['scenario_id'] for b in case_rows if b['recommended']=='True')
    case_worst=[scenario for scenario in names if Q.get((case_policy,scenario))==min(Q[case_policy,t] for t in names)] if case_policy in complete else []
    case_comparisons=[]
    for p0 in policies:
        pid=p0['policy_id'];first='R1_S25_D7_ABRUPT';second='R1_S75_D7_ABRUPT'
        if (pid,first) in Q and (pid,second) in Q:
            case_comparisons.append(dict(policy_id=pid,Q_S25=Q[pid,first],Q_S75=Q[pid,second],difference_S25_minus_S75=Q[pid,first]-Q[pid,second],S75_strictly_worse=Q[pid,second]<Q[pid,first]))
    prov=read(root/'docs/scenario_agent_v1/phase32p_label_recovery_diagnostic/exact_label_provenance.csv')
    catalog_rhs={r['effective_rhs_id'] for r in risks if r['scenario_id']!='NR'}
    historical={}
    for h in prov:
        if h['model_instance_id']==c.solver['target_model_instance_id'] and h['effective_rhs_id'] in catalog_rhs and json.loads(h['fixed_policy'])!=[915,0,0]:
            key=(json.dumps(json.loads(h['fixed_policy'])),h['effective_rhs_id'])
            check(key not in historical or historical[key]['Q_exact']==h['Q_exact'],'Historical catalog source conflict')
            historical[key]=h
    fallback=statistics.mean(int(h['Q_exact']) for h in historical.values())
    for b in case_rows:
        vals=[int(h['Q_exact']) for (policy,rhs),h in historical.items() if rhs==b['effective_rhs_id']]
        check(float(b['predicted_Q_from_history'])==float(statistics.mean(vals) if vals else fallback),'Frozen catalog audit mismatch')
    case=dict(policy=case_policy,recommendation=recommendation,true_worst=case_worst,Q_recommendation=Q.get((case_policy,recommendation)),
        Q_true_worst=min(Q[case_policy,t] for t in names) if case_policy in complete else None,
        historical_unique_policy_rhs=len(historical),historical_fallback_mean=fallback,frozen_scores=case_rows,
        source_provenance=list(historical.values()),true_Q_tie=False,
        diagnosis='Historical cross-coverage missing after policy exclusion -> constant fallback/predicted tie -> frozen hash tie-break. Not proof of true policy-dependent rank reversal; not evidence of ML incremental value.')
    atomic(out/'catalog_regret_474_case.json',case)
    case_report=f"""# Catalog regret 474 vehicle 专项核验

policy={case_policy}；冻结推荐={recommendation}；真实最坏集合={case_worst}。
推荐精确Q={case['Q_recommendation']}，最坏精确Q={case['Q_true_worst']}，regret={case['Q_recommendation']-case['Q_true_worst'] if case_worst else None} vehicle。

排除完整目标政策(915,0,0)后，预先存在的同目标实例历史数据在该六风险目录仅剩{len(historical)}个独立policy–RHS标签：fixed policy=(713,135,6)、R3_S75_D7_ABRUPT、精确Q=27286。五个RHS无历史值，按冻结规则使用其他policy历史均值27286回退；另一个RHS本身历史Q也为27286。六个预测分数因此全部并列；按冻结RHS哈希稳定排序，R1_S25(0645...)被推荐，R1_S75(9770...)排在第4。该哈希顺序只用于预测并列，不拆分真实最坏并列。

这是历史交叉覆盖稀疏、回退规则和预测并列处理共同造成的Catalog推荐错误。真实两场景在该政策不并列；其他政策的相对排序逐条列在catalog_case_pair_order_all_policies.csv，不能凭这次静态错误直接认定配置依赖或ML增量。无事后改基线，也没有用当前标签重新选择推荐。
"""
    (out/'catalog_regret_474_case.md').write_text(case_report,encoding='utf-8')
    wide=[]
    for pol in policies:
        row={k:pol[k] for k in ('policy_id','x_C','x_T','x_O','K','investment','support')}
        row.update({name:Q.get((pol['policy_id'],name)) for name in ['NR']+names});wide.append(row)
    mixed_effect=[]
    for budget in sorted({p['K'] for p in policies}):
        for scenario in names:
            ids=[p['policy_id'] for p in policies if p['K']==budget and p['policy_id'] in complete]
            losses=[Q[pid,'NR']-Q[pid,scenario] for pid in ids]
            mixed_effect.append(dict(K=budget,scenario_id=scenario,policies_compared=len(ids),loss_min=min(losses) if losses else None,
                loss_max=max(losses) if losses else None,within_budget_loss_range=max(losses)-min(losses) if losses else None,
                scope='Descriptive support contrasts; investments differ by integer rounding, not a causal intervention estimate'))
    retry_events=[]
    for path in c.state.rglob('*.retry.jsonl'):
        for line in path.read_text(encoding='utf-8').splitlines():
            event=json.loads(line);event['journal']=str(path.relative_to(root));retry_events.append(event)
    if retry_events:
        write_csv(data/'atomic_retry_events.csv',retry_events)
    outputs=[('policy_Q_wide.csv',wide),('mixed_policy_centered_loss_contrasts.csv',mixed_effect),('catalog_case_pair_order_all_policies.csv',case_comparisons),('policy_coverage.csv',coverage),('excluded_policy_pairs.csv',excluded),('scenario_policy_sensitivity.csv',sensitivity),('policy_rhs_matrix.csv',matrix),('oracle_resource_statistics.csv',resources),('risk_activation_by_cell.csv',activation),
        ('risk_activation_summary.csv',summaries),('policy_ranking_summary.csv',rankings),('policy_pair_diagnostics.csv',pairs),
        ('rank_reversal_evidence.csv',evidence),('worst_set_switch_evidence.csv',switches),('catalog_regret.csv',catalog),('risk_parameter_effects.csv',param_effect)]
    for name,rows in outputs:
        if rows:write_csv(data/name,rows)
        else:write_csv(data/name,[],fields=['status','reason'])
    full=[p for p in pairs if p['scope']=='FULL_SIX'];reg=[r['regret'] for r in catalog if r['complete_policy']]
    fresh=[r for r in resources if r['origin']=='NEW_ORACLE'];cont=load(c.state/'completion37/execution_outcome.json')
    cont['calls']=[q['query_id'] for q in c.queries if q['execution_action']=='NEW_EXACT_SOLVE' and q['query_id'] not in load(c.state/'completion37/scope.json')['preserved61']]
    audit=dict(ORACLE_PILOT_EXECUTION='COMPLETE' if len(Q)==98 else 'BLOCKED' if cont['status']=='BLOCKED' else 'PARTIAL',EXACT_MATRIX_CERTIFICATION='PASS' if len(Q)==98 else 'PARTIAL',
        RISK_ACTIVATION='DESCRIPTIVE_COUNTS_REPORTED',POLICY_DEPENDENT_RANK_VARIATION='OBSERVED' if any(p['strict_reversals'] for p in full) else 'NO_STRICT_REVERSAL_OBSERVED',
        WORST_SET_SWITCH_FOUND=any(p['disjoint_worst_switch'] for p in full),STATIC_CATALOG_REGRET=dict(valid=len(reg),mean=statistics.mean(reg) if reg else None,max=max(reg) if reg else None,zero_count=sum(v==0 for v in reg)),
        AGENT_V1_1_RESEARCH_DECISION=('INCOMPLETE_PILOT_NO_TRAINING_PENDING_INFRASTRUCTURE_REVIEW' if len(complete)<14 else 'NO_GO_RETRAINING_FOR_POLICY_AWARE_RANKING_ON_THIS_PILOT' if len(complete)==14 and not any(p['strict_reversals'] for p in full) and len({r['worst_set'] for r in rankings})==1 else 'HOLD_FOR_INDEPENDENT_RESULT_REVIEW; NO_AUTOMATIC_ML_TRAINING'),
        matrix_cells=98,certified_cells=len(Q),historical_reuse=7,new_exact_labels=len(Q)-7,complete_policies=len(complete),
        duplicate_policy_rhs=0,conflicting_certified_labels=0,missing_or_uncertified_cells=98-len(Q),excluded_incomplete_policy_pairs=len(excluded),full_catalog_policy_pairs=len(full),
        full_catalog_strict_reversal_policy_pairs=sum(p['strict_reversals']>0 for p in full),
        full_catalog_worst_set_changes=sum(p['worst_set_change'] for p in full),full_catalog_disjoint_switches=sum(p['disjoint_worst_switch'] for p in full),
        worst_set_diversity=len({r['worst_set'] for r in rankings}),
        solver_seconds_new_91=sum(r['runtime'] or 0 for r in fresh),summed_known_worker_wall_seconds=sum(r['wall_seconds'] for r in fresh if r['wall_seconds'] is not None),worker_wall_seconds_missing_count=sum(r['wall_seconds'] is None for r in fresh),atomic_retry_events=len(retry_events),
        peak_sampled_worker_RSS_bytes=max((r['peak_RSS_bytes'] or 0 for r in fresh),default=0),continuation=cont,
        EXECUTION_AUTHORIZED=False,ML_FITS=0,FORMAL_CCG_MODIFICATIONS=0,EXISTING_V1_MODIFICATIONS=0,
        protocol_id=c.audit['protocol_id'],runtime_binding=c.binding)
    original=load(c.review/'protected_files_before.json')
    failed_id=next(q['query_id'] for q in c.queries if q['policy_id']=='K644_T' and q['scenario_id']=='R3_S25_D7_ABRUPT')
    changed_allowed={str((c.state/p).relative_to(root)) for p in ['progress.json','authorization_current.json','cells/'+failed_id+'.json']}
    check(all(digest(root/p)==h for p,h in original.items() if p not in changed_allowed),'Protected source mutation')
    preserved=load(c.state/'completion37/scope.json')['preserved61']
    check(all(digest(c.state/'cells'/(key+'.json'))==h for key,h in preserved.items()),'Prior certified cells changed')
    grant=load(c.state/load(c.state/'authorization_current.json')['file']);check(grant['execution_authorized'] is False,'Authorization still enabled')
    from scenario_agent.oracle_pilot.native_io import STAGING_ROOT
    audit['staging_files_remaining']=len(list(STAGING_ROOT.iterdir()))
    atomic(out/'audit.json',audit)
    fam=[r for r in summaries if r['group_fields']=='family']
    text=['# Oracle pilot 完整矩阵执行与冻结统计诊断','',f"ORACLE_PILOT_EXECUTION: {audit['ORACLE_PILOT_EXECUTION']}；EXACT_MATRIX_CERTIFICATION: {audit['EXACT_MATRIX_CERTIFICATION']}。",'',
        f"认证{len(Q)}/98格，7历史复用、{len(Q)-7}新增；本次恢复执行{len(cont['calls'])}格，已有61格checkpoint SHA未改变。{len(complete)}/14政策具有完整六风险+NR目录。",
        '', '|风险族|有效/计划|正损失|零损失|激活率|loss min/median/max（vehicle）|','|---|---:|---:|---:|---:|---|']
    text += [f"|{r['group_values']}|{r['valid']}/{r['planned']}|{r['positive']}|{r['zero']}|{r['activation_rate']}|{r['loss_min']} / {r['loss_median']} / {r['loss_max']}|" for r in fam]
    text += ['',f"全六风险目录：{len(full)}个policy pair，{audit['full_catalog_strict_reversal_policy_pairs']}对存在strict reversal，worst set变更{audit['full_catalog_worst_set_changes']}对，互不相交worst switch {audit['full_catalog_disjoint_switches']}对，worst-set diversity={audit['worst_set_diversity']}。",
        '',f"静态Catalog推荐：{len(reg)}个完整政策，真实最坏命中{sum(r['is_worst'] is True for r in catalog)}，regret均值={audit['STATIC_CATALOG_REGRET']['mean']}、最大={audit['STATIC_CATALOG_REGRET']['max']} vehicle，零regret政策数={sum(v==0 for v in reg)}。分数与推荐来自原冻结表，未使用本轮policy标签更新。",
        '', '## 逐政策最坏集合与实际服务间距','', '|policy|worst set|worst Q|前两名margin|next distinct margin|','|---|---|---:|---:|---:|']
    text += [f"|{r['policy_id']}|{r['worst_set']}|{r['worst_Q']}|{r['worst_margin']}|{r['next_distinct_margin']}|" for r in rankings]
    text += ['', '## 比较口径和证据边界','',
        'policy_pair_diagnostics.csv同时提供完整六风险及S25/S75三族子目录的tau-b、strict reversal与tie transitions。两侧均严格场景对作为逆序率分母，分母0为NULL；tau未定义为NULL。真实最坏并列全部保留，不按名称拆分。rank_reversal_evidence.csv列出每次变化对应的四个精确Q；worst_set_switch_evidence.csv保留所有集合变更及是否互斥。',
        '', '同预算比较按same_K筛选，单/双/三位置用support_count_a/b分组。每对投资额同时保留；资本取整带来投资差，不能称严格等投入因果实验。risk_parameter_effects.csv比较同policy的两个严重度；severity相同比例不等于跨资源同物理损失。policy是复用比较单位，98个cell不能作为98个独立实验。',
        '', 'L2/L3零损失比例见上表，mixed-policy变化见逐政策worst set及same_K pair。是否需要configuration-aware排序必须同时考虑严格翻转、互斥worst switch与非零Catalog regret；不事后设置强/弱阈值，不将并列集合扩大视为严格排序翻转。',
        '',f"科研决策：{audit['AGENT_V1_1_RESEARCH_DECISION']}。若只出现tie transition或Catalog regret始终0，则没有本pilot中替代静态推荐的目标差证据；若存在严格翻转/非零regret，则只支持本固定网络和有限目录中的描述性配置依赖，不能推断ML必然有增量或跨网络泛化。",
        '', '## 执行、资源及身份链','',
        f"91次新增累计solver时间={audit['solver_seconds_new_91']:.6f}秒；已记录worker墙钟之和（缺失{audit['worker_wall_seconds_missing_count']}格，未填零）={audit['summed_known_worker_wall_seconds']:.3f}秒；本次37格执行墙钟={cont['progress']['cumulative_wall_clock_time']:.3f}秒；采样最大worker RSS={audit['peak_sampled_worker_RSS_bytes']} bytes。原TimeLimit180秒、Threads1、SoftMemLimit3 GB、MemLimit4 GB及全部容差未改变。Gurobi环境内存限制不是Python进程绝对内存保证，RSS也是采样值。",
        '', '原10013、RSS退出采样和WinError 5的全部失败/恢复记录与旧runner身份均保留。本次使用46项测试验收的修复runner恢复37格，原61格checkpoint逐字节不变；失败查询使用新002 attempt，原001 attempt未覆盖。优化意图不等同实际optimize计数；全pilot成功新增认证91格，之前两个优化前基础设施失败不增加独立样本。mutable进度及授权指针的旧版本在continuation中另存快照；旧报告的历史manifest仍保留，不静默重写。完整日志、MPS、primal、matrix、checkpoint SHA和冻结源码链可追溯。',
        '', f"执行授权已撤销；暂存目录剩余文件={audit['staging_files_remaining']}。ML_FITS=0、FORMAL_CCG_MODIFICATIONS=0、EXISTING_V1_MODIFICATIONS=0。不自动训练或合并PR；任何离线排序变化都不是C&CG端到端加速证据。"]
    (out/'oracle_pilot_execution_and_diagnostic_report.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
    paths={p for folder in (c.state,out) for p in folder.rglob('*') if p.is_file()};paths.update((Path(__file__),root/'scripts/resume_repaired_pilot_remaining.py',root/'scripts/resume_repaired_pilot_after_monitor_exit.py',root/'scripts/execute_authorized_remaining37.py'))
    write_csv(out/'sha256_manifest.csv',[dict(path=str(p.relative_to(root)),sha256=digest(p)) for p in sorted(paths)])
    check(all(digest(root/r['path'])==r['sha256'] for r in read(out/'sha256_manifest.csv')),'Final SHA failure')
    print(json.dumps({k:v for k,v in audit.items() if k.isupper() or k in ('certified_cells','full_catalog_strict_reversal_policy_pairs','full_catalog_disjoint_switches','worst_set_diversity')},ensure_ascii=False,indent=2))

if __name__=='__main__':main()

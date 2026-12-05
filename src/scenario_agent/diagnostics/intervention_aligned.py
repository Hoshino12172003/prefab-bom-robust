"""Classify actual RHS changes and diagnose existing exact policy/risk labels only."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau

BATTERY={"L1_CELL_RECEIPTS","L2_PACK_PRODUCTION","L3_PACK_TRANSPORT"}
ARCS={('battery-supplier_prod','battery-supplier_inv'):'L2_PACK_PRODUCTION',
      ('battery-supplier_inv','zp7'):'L3_PACK_TRANSPORT',
      ('engine-supplier_prod','engine-supplier_inv'):'EXT_ENGINE',
      ('gear-supplier_inv','zp7'):'EXT_GEAR',('seat-supplier_inv','zp7'):'EXT_SEAT'}
CELLS={f'componment_battery{i}' for i in (1,2,3)}
CLASSES=('L1_ONLY','L2_ONLY','L3_ONLY','L1_L2_L3_JOINT','EXT_ENGINE','EXT_GEAR','EXT_SEAT',
         'MIXED_INTERVENABLE_EXT','NOMINAL','OTHER')


def check(value,message):
    if not value:raise ValueError(message)


def digest(path):return sha256(path.read_bytes()).hexdigest()


def read(path):
    with path.open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))


def write_csv(path,rows,fields=None):
    with path.open('x',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields or list(rows[0]));writer.writeheader();writer.writerows(rows)


def write_json(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')


def classify(changes):
    resources=set()
    for key,value in changes:
        check(len(key)==4 and isinstance(value,int),'Unknown RHS shape/type')
        kind,i,j,t=key
        if kind=='receipt' and i=='battery-supplier_prod' and j in CELLS:
            resources.add('L1_CELL_RECEIPTS')
        elif kind=='capacity' and (i,j) in ARCS:resources.add(ARCS[i,j])
        else:resources.add('UNKNOWN:'+json.dumps(key,separators=(',',':')))
    if not resources:return 'NOMINAL',resources,False,'No effective RHS changes; nominal is a reference, not an intervention risk'
    if resources<=BATTERY:
        cls={'L1_CELL_RECEIPTS':'L1_ONLY','L2_PACK_PRODUCTION':'L2_ONLY','L3_PACK_TRANSPORT':'L3_ONLY'}[next(iter(resources))] if len(resources)==1 else 'L1_L2_L3_JOINT'
        return cls,resources,True,'Only battery receipt/production/transport RHS changes; retain irrespective of Q or severity'
    if resources&BATTERY:return 'MIXED_INTERVENABLE_EXT',resources,False,'Battery plus external/unknown resource; exclude from main subset, report separately'
    if len(resources)==1 and next(iter(resources)) in {'EXT_ENGINE','EXT_GEAR','EXT_SEAT'}:
        cls=next(iter(resources));return cls,resources,False,'Non-battery resource; ENGINE extension-only, GEAR/SEAT outside main candidate set per task scope'
    return 'OTHER',resources,False,'NON_BATTERY_JOINT or unknown RHS; not a pure battery risk; requested enum has no EXT_JOINT label'


def comparison(a,b):
    check(set(a)==set(b) and len(a)>=2,'Compare identical complete candidate sets only')
    ids=sorted(a);x=np.array([a[i] for i in ids]);y=np.array([b[i] for i in ids])
    tau=float(kendalltau(x,y,variant='b').statistic)
    strict=reverse=tiechange=0
    for i,j in combinations(range(len(ids)),2):
        u=int(np.sign(x[i]-x[j]));v=int(np.sign(y[i]-y[j]))
        if u and v:strict+=1;reverse+=u*v<0
        elif bool(u)!=bool(v):tiechange+=1
    worst=lambda q:{i for i,v in q.items() if v==min(q.values())}
    def top(q):
        threshold=sorted(q.values())[min(3,len(q))-1]
        return {i for i,v in q.items() if v<=threshold}
    ta,tb=top(a),top(b);wa,wb=worst(a),worst(b)
    return dict(kendall_tau_b=tau if np.isfinite(tau) else None,strict_comparable_pairs=strict,
        reversed_pairs=int(reverse),rank_reversal_rate=reverse/strict if strict else None,tie_state_changes=tiechange,
        top3_a=sorted(ta),top3_b=sorted(tb),top3_jaccard=len(ta&tb)/len(ta|tb),
        worst_a=sorted(wa),worst_b=sorted(wb),worst_identity_switch=wa!=wb)


def sensitivity(groups,rows_by_group,catalog,allowed=None,require_catalog=False):
    strata=defaultdict(dict);group_worst=[];counts=Counter()
    for g in groups:
        rows=[r for r in rows_by_group[g['group_key']] if allowed is None or r['effective_rhs_id'] in allowed]
        if len(rows)<2:continue
        q={r['effective_rhs_id']:int(r['Q_exact']) for r in rows}
        if require_catalog and set(q)!=allowed:continue
        policy=tuple(json.loads(g['policy_json']));key=tuple(sorted(q))
        if policy in strata[key]:check(strata[key][policy]==q,'Repeated exact policy/RHS conflict')
        strata[key][policy]=q
        worst=sorted(i for i,v in q.items() if v==min(q.values()))
        group_worst.append(dict(group_key=g['group_key'],policy=list(policy),worst_rhs_ids=worst,
            worst_scenarios=[catalog[i]['representative_id'] for i in worst],
            worst_families=sorted(set().union(*(set(catalog[i]['resources']) for i in worst)))))
        counts.update(worst)
    pairs=[];policy_sets=[]
    for candidate_set,policies in sorted(strata.items()):
        signature=sha256(json.dumps(candidate_set).encode()).hexdigest()
        for p,q in sorted(policies.items()):
            threshold=sorted(q.values())[min(3,len(q))-1]
            worst=[i for i,v in q.items() if v==min(q.values())]
            policy_sets.append(dict(candidate_set_id=signature,policy=list(p),Q_by_rhs=q,
                worst_scenarios=[catalog[i]['representative_id'] for i in sorted(worst)],
                worst_rhs_ids=sorted(worst),worst_families=sorted(set().union(*(set(catalog[i]['resources']) for i in worst))),
                top3_scenarios=sorted(catalog[i]['representative_id'] for i,v in q.items() if v<=threshold)))
        for p1,p2 in combinations(sorted(policies),2):
            row=comparison(policies[p1],policies[p2])
            families=lambda rhs:sorted(set().union(*(set(catalog[i]['resources']) for i in rhs)))
            row.update(candidate_set_id=signature,candidate_count=len(candidate_set),policy_a=list(p1),policy_b=list(p2),
                risk_family_switch=families(row['worst_a'])!=families(row['worst_b']))
            pairs.append(row)
    taus=[r['kendall_tau_b'] for r in pairs if r['kendall_tau_b'] is not None]
    reversals=[r['rank_reversal_rate'] for r in pairs if r['rank_reversal_rate'] is not None]
    names=lambda ids:sorted(catalog[i]['representative_id'] for i in ids)
    summary=dict(distinct_rhs=len(set().union(*(set(k) for k in strata))) if strata else 0,
        complete_ranking_groups=len(group_worst),distinct_policies=len({tuple(r['policy']) for r in group_worst}),
        unique_policy_candidate_units=len(policy_sets),pair_comparisons=len(pairs),
        worst_identity_diversity=len({i for g in group_worst for i in g['worst_rhs_ids']}),
        worst_tie_set_diversity=len({tuple(g['worst_rhs_ids']) for g in group_worst}),
        mean_pairwise_kendall_tau_b=float(np.mean(taus)) if taus else None,
        median_pairwise_kendall_tau_b=float(np.median(taus)) if taus else None,
        max_rank_reversal_rate=max(reversals) if reversals else None,
        mean_rank_reversal_rate=float(np.mean(reversals)) if reversals else None,
        top3_stability=float(np.mean([r['top3_jaccard'] for r in pairs])) if pairs else None,
        dominant_scenario_frequency=max(counts.values())/len(group_worst) if group_worst else None,
        dominant_scenarios=names([i for i,n in counts.items() if n==max(counts.values())]) if counts else [],
        worst_identity_switch_count=sum(r['worst_identity_switch'] for r in pairs),
        risk_family_switch_count=sum(r['risk_family_switch'] for r in pairs))
    return dict(summary=summary,policy_candidate_sets=policy_sets,pairs=pairs,group_worst=group_worst)


def run(root,output=None):
    root=Path(root).resolve();data=root/'experiments/scenario_agent_v1/data/v3'
    output=Path(output) if output else root/'docs/scenario_agent_v1/intervention_aligned'
    check(not output.exists(),'Refuse overwrite of diagnostic output directory')
    check(not any((data/n).exists() for n in ('oracle_queries_v3.csv','risk_catalog_v3.csv')),
          'Additional requested catalog found: review its identity mapping before reusing this diagnostic')
    # Protect all existing V1 data/results and formal optimizer source bytes.
    protected=list(data.rglob('*'))+list((root/'experiments/scenario_agent_v1/training/v1').rglob('*'))
    protected+=list((root/'src').glob('prefab*/**/*.py'))
    protected+=list((root/'docs/scenario_agent_v1').rglob('*'))
    before={p:digest(p) for p in protected if p.is_file()}
    sources={}
    def load(rel):
        path=root/rel;sources[rel]=digest(path);return read(path)
    prefix='experiments/scenario_agent_v1/data/v3/'
    scenarios=load(prefix+'scenario_catalog_v3.csv');labels=load(prefix+'y_labels_v1.csv')
    X=load(prefix+'X_features_v1.csv');groups=load(prefix+'group_manifest_v1.csv');calls=load(prefix+'oracle_calls_v3.csv')
    check(len(X)==len(labels)==len(calls)==576 and len(groups)==33,'Audited dataset counts conflict')
    contract=json.loads((data/'training_dataset_manifest.json').read_text(encoding='utf-8'))
    for rel,expected in contract['outputs'].items():check(digest(root/rel)==expected,'Frozen artifact changed: '+rel)
    raw_equiv=load('artifacts/v3_phase32b_20261111_214914/rhs_equivalence_audit.csv')
    equiv={r['scenario']:r for r in raw_equiv}
    lookup={};rhs_catalog={};classified=[]
    for row in scenarios:
        changes=json.loads(row['effective_changes_json']);cls,resources,aligned,reason=classify(changes)
        check(sha256(json.dumps(changes,separators=(',',':')).encode()).hexdigest()==row['effective_rhs_id'],'RHS signature conflict')
        e=equiv[row['scenario_id']]
        check(e['effective_rhs_sha256']==row['effective_rhs_id'] and int(e['changed_rows'])==len(changes)==int(row['changed_rows']),'Catalog/equivalence conflict')
        check(json.loads(e['raw_events'])==json.loads(row['raw_events_json']),'Raw event source conflict')
        check(len(json.loads(row['raw_events_json']))==int(row['event_count']),'Event count conflict')
        r=dict(scenario_id=row['scenario_id'],representative_id=row['representative_id'],effective_rhs_id=row['effective_rhs_id'],
            event_count=int(row['event_count']),changed_rows=len(changes),affected_resources=json.dumps(sorted(resources)),
            risk_class=cls,intervention_aligned=aligned,inclusion_reason=reason,source_file=row['source_file'],
            source_row=row['source_row'],diagnostic_status='DIAGNOSTIC_ONLY')
        lookup[row['scenario_id']]=dict(r,resources=sorted(resources))
        previous=rhs_catalog.get(row['effective_rhs_id'])
        if previous:check(previous['risk_class']==cls and previous['resources']==sorted(resources),'Alias classification conflict')
        else:rhs_catalog[row['effective_rhs_id']]=lookup[row['scenario_id']]
        classified.append(r)
    check(len(lookup)==40 and len(rhs_catalog)==38,'Risk catalog universe conflict')
    by_group=defaultdict(list);by_call={r['oracle_call_id']:r for r in calls};all_ids=set()
    for row in labels:
        sid=row['sample_id'];check(sid not in all_ids,'Duplicate original query');all_ids.add(sid)
        call=by_call[sid];scenario=lookup[row['scenario_id']]
        for name in ('scenario_id','effective_rhs_id','source_file_sha256','json_pointer'):
            check(call[name]==row[name],'Query identity conflict: '+name)
        check(scenario['effective_rhs_id']==row['effective_rhs_id'],'Scenario/RHS join conflict')
        check(call['solver_status']=='OPTIMAL' and int(call['best_bound'])==int(row['Q_exact']) and float(call['mip_gap'])==0,'Nonexact query')
        rel=row['source_file']
        if rel not in sources:sources[rel]=digest(root/rel)
        check(sources[rel]==row['source_file_sha256'],'Historical JSON hash conflict')
        original=json.loads((root/rel).read_text(encoding='utf-8'))
        _,field,index=row['json_pointer'].split('/');v=original[field][int(index)]
        check(v.get('service',v.get('value'))==int(row['Q_exact']),'Original JSON Q conflict')
        by_group[row['group_key']].append(row)
    aligned={r['effective_rhs_id'] for r in classified if r['intervention_aligned']}
    retained=[r for r in labels if r['effective_rhs_id'] in aligned]
    group_diagnostics=[];eligible=set()
    for g in groups:
        original=by_group[g['group_key']];check(len(original)==int(g['candidate_count']),'Incomplete original group')
        rows=[r for r in original if r['effective_rhs_id'] in aligned]
        complete={r['effective_rhs_id'] for r in rows}==aligned and len(rows)>=2
        if complete:eligible.add(g['group_key'])
        group_diagnostics.append(dict(group_key=g['group_key'],run_id=g['run_id'],master_state_id=g['master_state_id'],
            policy_json=g['policy_json'],objective_version=g['objective_version'],original_candidate_set_hash=g['candidate_set_hash'],
            original_complete=g['complete'],original_candidate_count=len(original),retained_candidate_count=len(rows),
            retains_original_candidate_set=len(rows)==len(original),aligned_catalog_complete=complete,ranking_evaluation_eligible=complete,
            subset_status='COMPLETE_CONDITIONAL_CATALOG' if complete else 'INSUFFICIENT_CANDIDATES' if rows else 'EXCLUDED_EMPTY',
            retained_scenarios_json=json.dumps([r['scenario_id'] for r in rows]),sample_ids_json=json.dumps([r['sample_id'] for r in rows]),
            expected_aligned_rhs_json=json.dumps(sorted(aligned)),diagnostic_status='DIAGNOSTIC_ONLY'))
    group_policy={g['group_key']:tuple(json.loads(g['policy_json'])) for g in groups}
    baseline=sensitivity(groups,by_group,rhs_catalog)
    after=sensitivity(groups,by_group,rhs_catalog,aligned,True)
    matching=[g for g in groups if g['group_key'] in eligible]
    before_matched=sensitivity(matching,by_group,rhs_catalog)
    distribution=[]
    for cls in CLASSES:
        rows=[r for r in labels if lookup[r['scenario_id']]['risk_class']==cls]
        distribution.append(dict(risk_class=cls,queries=len(rows),distinct_rhs=len({r['effective_rhs_id'] for r in rows}),
            distinct_scenarios=len({r['scenario_id'] for r in rows})))
    policy_counts=Counter(group_policy[r['group_key']] for r in retained)
    special=[]
    for name in ('E_11','S_4','S_7','BS_OVERLAP'):
        rows=[r for r in labels if r['scenario_id']==name]
        top_count=0
        for r in rows:
            vals=sorted(int(v['Q_exact']) for v in by_group[r['group_key']])
            top_count+=int(r['Q_exact'])<=vals[min(3,len(vals))-1]
        cat=lookup.get(name,{})
        special.append(dict(scenario_id=name,query_count=len(rows),policy_coverage=sorted({group_policy[r['group_key']] for r in rows}),
            worst_count=sum(int(r['is_worst']) for r in rows),top3_count=top_count,risk_class=cat.get('risk_class'),
            intervention_aligned=cat.get('intervention_aligned',False),retain_in_main_subset=cat.get('intervention_aligned',False)))
    ranges=[]
    for rhs in sorted(aligned):
        values={}
        for r in retained:
            if r['effective_rhs_id']!=rhs:continue
            p=group_policy[r['group_key']];q=int(r['Q_exact'])
            if p in values:check(values[p]==q,'Repeated policy/RHS has conflicting exact Q')
            values[p]=q
        q=list(values.values())
        ranges.append(dict(scenario_id=rhs_catalog[rhs]['representative_id'],effective_rhs_id=rhs,policy_count=len(q),
            Q_by_policy=json.dumps({str(p):v for p,v in sorted(values.items())}),Q_min=min(q),Q_max=max(q),Q_range=max(q)-min(q),
            Q_population_variance=float(np.var(q)),near_policy_invariant_Q=max(q)-min(q)<=1,
            diagnostic_threshold='range <= 1 vehicle; population variance across distinct observed policies, missing policies not imputed'))
    legacy=load('artifacts/v3_phase31r_20261111_202237/direct_fixed_raw.csv')
    legacy_manifest=load('artifacts/v3_phase31r_20261111_202237/sha256_manifest.csv')
    legacy_sha=[r['sha256'] for r in legacy_manifest if r['path']=='artifacts/v3_phase31r_20261111_202237/direct_fixed_raw.csv']
    check(len(legacy_sha)==1 and legacy_sha[0]==sources['artifacts/v3_phase31r_20261111_202237/direct_fixed_raw.csv'],
          'Historical fixed-policy manifest conflict')
    legacy_policies={r['policy_id']:(r['x_C'],r['x_T'],r['x_O']) for r in legacy}
    legacy_info=dict(source='artifacts/v3_phase31r_20261111_202237/direct_fixed_raw.csv',rows=len(legacy),
        distinct_policies=len(legacy_policies),policies=legacy_policies,distinct_scenarios=len({r['scenario_id'] for r in legacy}),
        exact_rows=sum(r['status']=='OPTIMAL' and float(r['gap'])==0 and r['Q_direct']==r['bound'] for r in legacy),
        labels=sorted({r['label'] for r in legacy}),scopes=sorted({r['scope'] for r in legacy}),source_manifest_verified=True,
        compatibility='CANDIDATE_FOR_SEPARATE_RESTORATION_ONLY: no model_instance_id/effective_rhs_id in raw CSV; verify original code, events, stressed initial state, objective, units, budget and exact certificates before reuse')
    result=dict(status='DIAGNOSTIC_ONLY',RISK_SET_MISMATCH_CONFIRMED='YES',INTERVENTION_ALIGNED_RANK_VARIATION='NONE' if after['summary']['pair_comparisons'] and after['summary']['max_rank_reversal_rate']==0 and after['summary']['worst_identity_switch_count']==0 else 'WEAK',
        CURRENT_POLICY_COVERAGE='INSUFFICIENT',RETRAIN_V1_1_WITH_EXISTING_DATA='NO_GO',NEED_ADDITIONAL_MIXED_POLICY_ORACLE_DATA='CONDITIONAL',
        missing_requested_files=['oracle_queries_v3.csv','risk_catalog_v3.csv'],actual_query_file='oracle_calls_v3.csv',
        classification_counts=distribution,original_queries=576,aligned_queries=len(retained),aligned_rhs=len(aligned),
        aligned_policy_queries={str(p):n for p,n in sorted(policy_counts.items())},aligned_distinct_policies=len(policy_counts),
        policy_915_share=policy_counts[(915,0,0)]/len(retained),original_policy_915_share=sum(group_policy[r['group_key']]==(915,0,0) for r in labels)/576,
        ranking_groups=len(eligible),ranking_policies=after['summary']['distinct_policies'],unchanged_original_groups=sum(g['retains_original_candidate_set'] for g in group_diagnostics),
        before=baseline,after=after,before_matched=before_matched,special_scenarios=special,scenario_policy_ranges=ranges,legacy_fixed_policy_inventory=legacy_info,
        fits=dict(Ridge=0,GB=0,Pairwise=0),gurobi_calls=0,formal_ccg_modifications=0,input_sha256=sources)
    output.mkdir(parents=True)
    write_csv(output/'risk_set_classification.csv',classified)
    manifest=[dict(r,included_in_main_subset=r['intervention_aligned'],query_count=sum(v['scenario_id']==r['scenario_id'] for v in labels)) for r in classified]
    write_csv(output/'intervention_aligned_scenario_manifest.csv',manifest)
    feature_rows=[];label_rows=[]
    for row in retained:
        feature_rows.append(dict(sample_id=row['sample_id'],oracle_call_id=row['oracle_call_id'],group_key=row['group_key'],
            original_X_data_row=row['X_data_row'],diagnostic_status='DIAGNOSTIC_ONLY',**X[int(row['X_data_row'])-1]))
        candidates=[r for r in by_group[row['group_key']] if r['effective_rhs_id'] in aligned]
        unique=sorted({int(r['Q_exact']) for r in candidates});ok=row['group_key'] in eligible
        label_rows.append(dict(row,diagnostic_status='DIAGNOSTIC_ONLY',ranking_evaluation_eligible=ok,
            diagnostic_dense_rank=unique.index(int(row['Q_exact']))+1 if ok else None,
            diagnostic_is_worst=int(int(row['Q_exact'])==unique[0]) if ok else None,
            diagnostic_label_scope='complete_predefined_three_battery_RHS_catalog' if ok else 'NOT_ELIGIBLE_ORIGINAL_LABELS_RETAINED'))
    write_csv(output/'X_features_v1_intervention_aligned.csv',feature_rows)
    write_csv(output/'y_labels_v1_intervention_aligned.csv',label_rows)
    write_csv(output/'group_manifest_v1_intervention_aligned.csv',group_diagnostics)
    write_csv(output/'scenario_policy_sensitivity.csv',ranges)
    write_csv(output/'special_scenarios.csv',[dict(r,policy_coverage=json.dumps(r['policy_coverage'])) for r in special])
    summaries=[dict(scope=name,**value['summary']) for name,value in (('before_all_complete_groups',baseline),('before_same_two_policies_32_and_38_candidates',before_matched),('after_complete_conditional_three_candidates',after))]
    write_csv(output/'before_after_comparison.csv',[dict(r,dominant_scenarios=json.dumps(r['dominant_scenarios'])) for r in summaries])
    write_json(output/'diagnostic_details.json',result)
    report=render(result,group_diagnostics)
    with (output/'intervention_aligned_diagnostic.md').open('x',encoding='utf-8',newline='\n') as stream:stream.write(report)
    check(before=={p:digest(p) for p in before},'Existing V1 data/results or optimizer source modified')
    write_json(output/'diagnostic_provenance.json',dict(status='DIAGNOSTIC_ONLY',implementation_sha256=digest(Path(__file__)),
        protected_file_count=len(before),protected_input_sha256={str(p.relative_to(root)):h for p,h in before.items()},
        outputs_sha256={p.name:digest(p) for p in output.iterdir() if p.is_file()},fits=result['fits'],gurobi_calls=0,formal_ccg_modifications=0))
    return result


def render(r,groups):
    text='# Scenario Agent V1.1 intervention-aligned risk-set diagnostic\n\n'
    for k in ('RISK_SET_MISMATCH_CONFIRMED','INTERVENTION_ALIGNED_RANK_VARIATION','CURRENT_POLICY_COVERAGE','RETRAIN_V1_1_WITH_EXISTING_DATA','NEED_ADDITIONAL_MIXED_POLICY_ORACLE_DATA'):
        text+=f"- {k}: **{r[k]}**\n"
    text+='\n## 文件与分类边界\n\n请求中的oracle_queries_v3.csv、risk_catalog_v3.csv不存在；没有生成替代同名文件。实际核对scenario_catalog_v3.csv、oracle_calls_v3.csv、y/group/X及25份原始JSON，并与rhs_equivalence_audit.csv逐项核对。分类仅由effective_changes_json的receipt/capacity节点和物料键决定；名称不参与判断。\n\n'
    text+='L1=上游三类电芯receipt，L2=battery-supplier_prod→battery-supplier_inv能力，L3=battery-supplier_inv→zp7能力；仅其单类与纯battery联合进入主集。NOMINAL仅作参考，不进入风险主集。混合场景全部单列排除。OTHER包括纯非battery联合：原给定枚举没有EXT_JOINT，不把Engine+Seat误写为Engine-only。Engine/其他外部风险的角色限制来自本次任务范围，缺少独立risk_catalog文件，不能据此宣称已核验该文件的角色标签。\n\n'
    text+='|risk class|queries|distinct RHS|distinct scenarios|\n|---|---:|---:|---:|\n'
    for d in r['classification_counts']:text+=f"|{d['risk_class']}|{d['queries']}|{d['distinct_rhs']}|{d['distinct_scenarios']}|\n"
    text+=f"\n主集{r['aligned_queries']}/576条（{r['aligned_queries']/576:.2%}），{r['aligned_rhs']} RHS；{r['aligned_distinct_policies']}政策仍有至少一条标签。各政策查询：{r['aligned_policy_queries']}。915政策占{r['policy_915_share']:.2%}，原占{r['original_policy_915_share']:.2%}。只存在B_RECEIPT_1、B_PROD_4、B_SHIP_4三个主风险，没有纯battery联合标签可新增。\n\n"
    text+='## 完整组定义与可比性\n\n33个原组均为原候选集合上的完整精确查询；过滤后没有任何组保留全部原候选。这里绝不称过滤组仍是原完整组。只有原先32和38候选目录的共4组覆盖事前定义的全部3个battery RHS，可重建为“完整条件子目录组”，覆盖915与350两个政策；重复组折叠后仅2个policy–candidate-set单位、1次policy pair比较。其余9个保留组只有L1一项，另20组为空，均不用于排序评价。若要求原候选集合一项不能改变，则过滤后可评价原组为0。\n\n'
    text+='|policy|original n|retained n|eligible conditional catalog|group identity|\n|---|---:|---:|---|---|\n'
    for g in groups:text+=f"|{g['policy_json']}|{g['original_candidate_count']}|{g['retained_candidate_count']}|{g['ranking_evaluation_eligible']}|{g['group_key']}|\n"
    text+='\nX诊断文件包含原84列及独立身份/状态元数据，不是新的模型X规范；ID不作为模型特征。y保留原组is_worst/dense_rank及原scope，新增diagnostic_*仅用于4个合格条件组，其余为NULL。不得将原组标签直接冒充子目录标签。\n\n'
    text+='## Before / after\n\n|metric|before all original groups|before matched 32/38 candidates|after complete 3 candidates|\n|---|---|---|---|\n'
    keys=('distinct_rhs','complete_ranking_groups','distinct_policies','worst_identity_diversity','mean_pairwise_kendall_tau_b','median_pairwise_kendall_tau_b','max_rank_reversal_rate','mean_rank_reversal_rate','top3_stability','dominant_scenario_frequency','worst_identity_switch_count','risk_family_switch_count')
    for k in keys:text+=f"|{k}|{r['before']['summary'][k]}|{r['before_matched']['summary'][k]}|{r['after']['summary'][k]}|\n"
    text+='\n政策pair只比较完全相同候选RHS集合；重复调用和重复policy–candidate-set折叠。before_all中的嵌套候选目录不是独立样本，其汇总不直接与after作因果比较；中列限定相同两政策，但包含32/38两个嵌套目录（两次非独立配对比较），after则合并为同一三候选目录（仅一次）。不能把候选数32/38→3与政策数5→2混作政策学习改善。逆序率分母为两政策均严格可排序的场景对，任一侧并列不计严格逆序，另记录tie_state_changes。top-3按第三个Q阈值含全部并列；三个候选时Jaccard=1是机械结果，不是稳定性强证据。dominant频率为候选worst tie set包含某RHS的组比例，不按名字去重别名。\n\n'
    text+='所有policy的worst tie set、top3和逐pair tau/逆序/tie变化见diagnostic_details.json，不从不同候选集合拼成假想全目录排名。after只有两个政策可比较，worst均为L1；其Q向量整体相差565辆，L2/L3并列关系保留。无worst identity或L1/L2/L3家族切换。\n\n'
    text+='## 场景数值敏感性\n\n|scenario|observed policies|Q range|population variance|near Q-invariant (≤1 vehicle)|\n|---|---:|---:|---:|---|\n'
    for v in r['scenario_policy_ranges']:text+=f"|{v['scenario_id']}|{v['policy_count']}|{v['Q_range']}|{v['Q_population_variance']}|{v['near_policy_invariant_Q']}|\n"
    text+='\nQ变动不等于排序变动。方差按不同观测policy等权、ddof=0计算，重复调用不增加权重，缺少的其他政策标签不补零。L1可看5政策的Q，L2/L3只覆盖2政策；不能把单例子集当作5政策排序证据。\n\n'
    text+='## 四个指定场景\n\n|scenario|queries|policy count|original worst count|tie-inclusive top3 count|class|retain|\n|---|---:|---:|---:|---:|---|---|\n'
    for s in r['special_scenarios']:text+=f"|{s['scenario_id']}|{s['query_count']}|{len(s['policy_coverage'])}|{s['worst_count']}|{s['top3_count']}|{s['risk_class']}|{s['retain_in_main_subset']}|\n"
    text+='\n逐场景policy清单见special_scenarios.csv。排除原因仅是干预边界：E_11属于Engine，S_4/S_7属于Seat，BS_OVERLAP为battery+Seat。没有因某场景Q太低或“太强”而删样本。\n\n'
    text+='## 归因、Catalog优势与下一步\n\n1. 风险集合组成错配已确认，但不能量化“V1负结果中有多少由错配导致”。仅3.65%查询属于主风险且可比政策骤减，缺少受控数据；不能把组成比例当作因果贡献比例。\n2. 只保留L1/L2/L3后，当前可比两政策的worst仍是同一L1，未观察到configuration-aware排序信号。\n3. 未重训、未重新拟合Catalog或ML；相同三候选的排序完全相同，现有标签不显示Catalog天然优势明显下降。候选仅3、top3必全中，指标更容易饱和。\n4. 原5政策没有OEM正buffer、没有C/T/O混合；合格主目录组更只覆盖2政策，覆盖不足。现有576不能直接进入V1.1正式重训：NO_GO。\n5. 建议优先只读恢复现成20个C/T/O/M fixed-policy标签，再单独验证模型/状态/目标/RHS/预算与单位兼容；不要在本任务合并它们。仅当恢复后仍缺独立混合政策、家族切换与足量完整组，才进入另行授权的Oracle采集设计。新增数据需求为CONDITIONAL，不是当前授权运行求解。\n\n'
    legacy=r['legacy_fixed_policy_inventory']
    text+=f"可恢复线索：{legacy['source']}，{legacy['rows']}条、{legacy['distinct_policies']}政策、{legacy['distinct_scenarios']}场景；{legacy['exact_rows']}行具OPTIMAL/零gap/相等bound字段。标签{legacy['labels']}、scope={legacy['scopes']}。该表缺model_instance_id/effective_rhs_id，故同源XLSB不等于可直接合并；本次只盘点，不认证兼容或重建新训练标签。\n\n"
    text+='## 执行约束与溯源\n\n所有输出为DIAGNOSTIC_ONLY。Ridge fits=0；GB fits=0；Pairwise fits=0；Gurobi calls=0；formal C&CG modifications=0。未预测/重评模型性能。diagnostic_provenance.json记录保护的既有V1文件与代码SHA-256、全部新输出SHA和脚本SHA；原数据与结果逐字节不变。\n'
    return text


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[3])
    args=parser.parse_args()
    r=run(args.root)
    print(json.dumps({k:r[k] for k in ('aligned_queries','ranking_groups','ranking_policies','RETRAIN_V1_1_WITH_EXISTING_DATA')},indent=2))

"""Read-only label analysis of the stopped pilot; no optimizer import or invocation."""
from pathlib import Path
from collections import Counter
from itertools import combinations
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.contract import Context,PROTOCOL,atomic,load,fingerprint
from scenario_agent.oracle_pilot.engine import cell_state,query_signature,save_cell
from scenario_agent.diagnostics.intervention_aligned import check,read,digest,write_csv


def main():
    root=Path(__file__).resolve().parents[1];ctx=Context(root);ctx.verify_review()
    out=root/'docs/scenario_agent_v1/oracle_pilot_execution';results=ctx.state/'results'
    check(not out.exists() and not results.exists(),'Refuse overwrite of execution report/results')
    outcome=load(ctx.state/'supervised_execution_outcome.json')
    check(outcome['status']=='BLOCKED','This stopped-run report requires a blocked execution')
    grant=load(ctx.state/load(ctx.state/'authorization_current.json')['file'])
    check(grant['execution_authorized'] is False,'Execution hold/revocation is required')
    source_snapshot=load(ctx.state/'protected_source_snapshot.json')
    check(all(digest(root/rel)==h for rel,h in source_snapshot.items()),'Protected original source changed')
    # Materialize only the seven already frozen historical certificates: no new solve.
    for q in ctx.queries:
        if q['cell_status']=='REUSE_CERTIFIED':
            check(cell_state(ctx,q)['state']=='PENDING','Unexpected reuse checkpoint')
            save_cell(ctx,q,dict(query_signature=query_signature(ctx,q),kind='HISTORICAL_REUSE',certificate_valid=True,
                Q_exact=int(q['Q_reused']),source_file=q['reuse_source_file'],source_pointer=q['reuse_source_pointer'],source_log=q['reuse_log']))
    out.mkdir(parents=True);results.mkdir(parents=True)
    matrix=[];certificates=[];failures=[];worker_hash_differences=[]
    risk={r['effective_rhs_id']:r for r in read(root/PROTOCOL/'frozen_risk_catalog.csv')}
    policies=read(root/PROTOCOL/'frozen_policy_manifest.csv')
    for q in ctx.queries:
        s=cell_state(ctx,q);r=s.get('result',{});p=ctx.state/'cells'/(q['query_id']+'.json')
        row={k:q[k] for k in ('query_id','policy_id','fixed_policy','scenario_id','effective_rhs_id','model_instance_id','objective_version')}
        row.update(cell_state=s['state'],label_source='HISTORICAL_REUSE' if q['cell_status']=='REUSE_CERTIFIED' else 'NEW_ORACLE',
            certificate_valid=r.get('certificate_valid',False),Q_exact=r.get('Q_exact'),is_nominal=q['is_nominal']=='True',
            checkpoint_file=str(p.relative_to(root)) if p.exists() else None,source_file=q['reuse_source_file'] or None,
            source_pointer=q['reuse_source_pointer'] or None,failure_reason=r.get('failure_reason'))
        matrix.append(row)
        certificates.append(dict(query_id=q['query_id'],certificate_valid=row['certificate_valid'],status=s['state'],Q_exact=row['Q_exact'],
            certificate_origin=row['label_source'],new_exact_matrix_residual=r.get('exact_matrix_residual'),
            new_integer_residual=r.get('integer_residual'),new_solver_runtime_seconds=r.get('Runtime'),checkpoint_file=row['checkpoint_file']))
    for folder in sorted((ctx.state/'attempts').glob('*/*')):
        if not (folder/'intent.json').exists():continue
        intent=load(folder/'intent.json');packet=load(folder/'packet.json') if (folder/'packet.json').exists() else {}
        phase=load(folder/'phase.json')['phase'] if (folder/'phase.json').exists() else None
        row=dict(query_id=intent['query']['query_id'],policy_id=intent['query']['policy_id'],scenario_id=intent['query']['scenario_id'],
            attempt_id=folder.name,phase=phase,status=packet.get('status'),error_code=packet.get('error_code'),
            failure_reason=packet.get('failure_reason'),objective=packet.get('ObjVal'),bound=packet.get('ObjBound'),gap=packet.get('MIPGap'),
            optimize_reached=False,complete_model_built=False,solver_log_exists=(folder/'solver.log').exists(),
            worker_stdout_file=str((folder/'worker_stdout.log').relative_to(root)),worker_stdout_sha256=digest(folder/'worker_stdout.log'))
        failures.append(row)
        for name,h in packet.get('artifact_sha256',{}).items():
            if digest(Path(name))!=h:worker_hash_differences.append(dict(path=str(Path(name).relative_to(root)),raw_worker_packet_sha256=h,actual_sha256=digest(Path(name))))
    check(len(failures)==1 and failures[0]['error_code']==10013 and failures[0]['phase']=='BUILDING','Unexpected failure evidence')
    source_code=(root/'src/scenario_agent/oracle_pilot/worker.py').read_text(encoding='utf-8')
    check(source_code.index("model.Params.LogFile=str(folder/'solver.log')")<source_code.index('block=add_recourse_block')<source_code.index('model.optimize()'),'Failure chronology changed')
    certified=[r for r in matrix if r['certificate_valid']]
    check(len(certified)==7 and len({r['query_id'] for r in matrix})==98,'Unexpected matrix coverage/duplicate')
    by_key={(r['policy_id'],r['effective_rhs_id']):r for r in matrix}
    nominal={r['policy_id']:r for r in certified if r['is_nominal']}
    activation=[];policy_availability=[];catalog=[]
    for row in matrix:
        if row['is_nominal']:continue
        nr=nominal.get(row['policy_id']);paired=row['certificate_valid'] and nr is not None
        loss=nr['Q_exact']-row['Q_exact'] if paired else None
        check(loss is None or loss>=0,'Certified nominal monotonicity violation')
        activation.append(dict(policy_id=row['policy_id'],scenario_id=row['scenario_id'],effective_rhs_id=row['effective_rhs_id'],
            risk_family=risk[row['effective_rhs_id']]['risk_family'],Q_exact=row['Q_exact'],Q_nominal=nr['Q_exact'] if nr else None,
            actual_disruption_loss=loss,is_active=loss>0 if loss is not None else None,
            paired_exact_available=paired,evidence_origin=row['label_source'],scope='AVAILABLE_HISTORICAL_PAIRS_ONLY' if paired else 'UNAVAILABLE'))
    for p in policies:
        rows=[r for r in matrix if r['policy_id']==p['policy_id']];valid=sum(r['certificate_valid'] for r in rows)
        policy_availability.append(dict(policy_id=p['policy_id'],K=p['K'],support=p['support'],
            certified_cells=valid,planned_cells=7,exact_nominal_available=p['policy_id'] in nominal,complete_ranking_group=valid==7,
            worst_set=None,worst_margin=None,next_distinct_margin=None,evaluation_status='NOT_EVALUABLE_INCOMPLETE_FROZEN_CATALOG'))
    # The actual stopped run has no complete six-risk-plus-NR group: never infer a worst set from a partial menu.
    check(not any(p['complete_ranking_group'] for p in policy_availability),'Unexpected complete ranking group')
    baseline=read(root/PROTOCOL/'frozen_catalog_baseline.csv')
    for b in baseline:
        if b['recommended']!='True':continue
        actual=by_key[b['policy_id'],b['effective_rhs_id']]
        catalog.append(dict(policy_id=b['policy_id'],recommended_scenario=b['scenario_id'],effective_rhs_id=b['effective_rhs_id'],
            frozen_historical_predicted_Q=b['predicted_Q_from_history'],recommendation_Q_exact=actual['Q_exact'],
            true_catalog_min_Q=None,regret=None,is_true_worst=None,evaluation_status='NOT_EVALUABLE_NO_COMPLETE_POLICY',
            baseline_source='UNCHANGED frozen_catalog_baseline.csv; no pilot-Q recomputation'))
    family_summary=[]
    for family in ('L1','L2','L3'):
        all_rows=[r for r in activation if r['risk_family']==family];v=[r['actual_disruption_loss'] for r in all_rows if r['paired_exact_available']]
        family_summary.append(dict(risk_family=family,planned_pairs=len(all_rows),available_pairs=len(v),missing_pairs=len(all_rows)-len(v),
            zero_loss_count=sum(x==0 for x in v),positive_loss_count=sum(x>0 for x in v),negative_loss_count=sum(x<0 for x in v),
            zero_loss_proportion=sum(x==0 for x in v)/len(v) if v else None,activation_rate=sum(x>0 for x in v)/len(v) if v else None,
            loss_min=min(v) if v else None,loss_max=max(v) if v else None,loss_mean=sum(v)/len(v) if v else None,
            evidence_scope='ONLY PREEXISTING K644_C HISTORICAL CERTIFICATES; NOT A COMPLETED PILOT'))
    pairs=[dict(policy_a=a['policy_id'],policy_b=b['policy_id'],complete_shared_catalog=False,kendall_tau_b=None,
        strict_rank_reversals=None,rank_reversal_rate=None,tie_to_strict=None,strict_to_tie=None,worst_set_switch=None,
        disjoint_worst_set_switch=None,evaluation_status='NOT_EVALUABLE_INCOMPLETE_GROUPS') for a,b in combinations(policies,2)]
    for name,rows in [('policy_rhs_matrix.csv',matrix),('exact_certification_results.csv',certificates),('failure_evidence.csv',failures),
        ('risk_activation_by_cell.csv',activation),('risk_activation_summary_partial.csv',family_summary),
        ('policy_ranking_availability.csv',policy_availability),('policy_pair_diagnostics.csv',pairs),('catalog_regret.csv',catalog)]:
        write_csv(results/name,rows)
    progress=load(ctx.state/'progress.json');atomic(ctx.state/'progress_at_block.json',progress)
    progress.update(historical_reused_cells=7,execution_status='BLOCKED',current_query_identity=None,optimization_calls=0,
        fully_built_models=0,execution_authorized=False,stop_reason='Gurobi 10013 setting LogFile before recourse construction')
    atomic(ctx.state/'progress.json',progress)
    audit=dict(ORACLE_PILOT_EXECUTION='BLOCKED',EXACT_MATRIX_CERTIFICATION='PARTIAL',
        RISK_ACTIVATION='NOT_EVALUABLE_AS_FULL_PILOT',POLICY_DEPENDENT_RANK_VARIATION='NOT_EVALUABLE',
        WORST_SET_SWITCH_FOUND='NOT_EVALUABLE',STATIC_CATALOG_REGRET='NOT_EVALUABLE',
        AGENT_V1_1_RESEARCH_DECISION='NO_GO_PENDING_EXECUTION_REPAIR_AND_INDEPENDENT_REVIEW',ML_FITS=0,
        FORMAL_CCG_MODIFICATIONS=0,EXISTING_V1_MODIFICATIONS=0,EXECUTION_AUTHORIZED=False,
        planned_matrix_cells=98,certified_matrix_cells=7,certified_matrix_coverage=7/98,certified_historical_reuse=7,
        planned_new_queries=91,attempted_new_queries=1,unattempted_new_queries=90,new_exact_labels=0,
        Gurobi_optimize_calls=0,fully_built_recourse_models=0,uncertified_attempts=1,failed_attempts=1,
        complete_ranking_groups=0,exact_nominal_policies=len(nominal),policies_missing_exact_nominal=12,
        duplicate_labels=0,conflicting_certified_labels=0,missing_or_uncertified_cells=91,
        observed_paired_risk_labels=5,paired_label_origin='PREEXISTING_HISTORICAL_REUSE_ONLY',
        environment_check=load(ctx.state/'environment_check.json'),execution_progress=progress,
        first_three_gate='FAILED_ON_FIRST_QUERY; SECOND/THIRD NOT STARTED',failure=failures[0],
        protected_source_files_unchanged=True,protected_source_files_checked=len(source_snapshot),
        frozen_runner_and_protocol_unchanged=True,resource_limits_unchanged=True,automatic_retries=0,
        current_grant_revoked_after_failure=True,raw_worker_packet_hash_differences=worker_hash_differences,
        final_archive_manifest_scope='All execution artifacts and reports, original evidence retained; exclude SHA256 manifest itself',
        unresolved_root_cause='Gurobi fails to open the absolute log path containing Chinese characters; encoding compatibility is a hypothesis, not proven by this stopped execution')
    atomic(out/'execution_audit.json',audit)
    columns=['|风险族|计划风险–NR配对|已有精确配对|正损失|零损失|损失范围（vehicle）|','|---|---:|---:|---:|---:|---|']
    columns += [f"|{r['risk_family']}|{r['planned_pairs']}|{r['available_pairs']}|{r['positive_loss_count']}|{r['zero_loss_count']}|{r['loss_min']}–{r['loss_max']}|" for r in family_summary]
    report=f'''# Oracle Pilot 正式执行与阻断报告

**ORACLE_PILOT_EXECUTION: BLOCKED**。已按用户授权启动真实执行，首个查询失败后立即停止，没有重试或继续剩余查询。

|结论字段|结果|
|---|---|
|EXACT_MATRIX_CERTIFICATION|PARTIAL：7/98，全部为已有历史复用|
|RISK_ACTIVATION|NOT_EVALUABLE_AS_FULL_PILOT|
|POLICY_DEPENDENT_RANK_VARIATION|NOT_EVALUABLE|
|WORST_SET_SWITCH_FOUND|NOT_EVALUABLE|
|STATIC_CATALOG_REGRET|NOT_EVALUABLE|
|AGENT_V1_1_RESEARCH_DECISION|NO_GO_PENDING_EXECUTION_REPAIR_AND_INDEPENDENT_REVIEW|
|ML_FITS|0|
|FORMAL_CCG_MODIFICATIONS|0|
|EXISTING_V1_MODIFICATIONS|0|

## 授权及真实环境

使用已测试的authorize命令追加独立授权，范围仅91格、无额外重试；原冻结授权文件仍为false。核验2806个来源SHA、冻结协议、runner、query清单和checkpoint目录。Python 3.12.7、Gurobi runtime/distribution 13.0.1，Env.start成功；没有验证完整规模MILP优化的license可用性。启动时可用RAM约{audit['environment_check']['available_RAM_bytes']/1e9:.3f} GB、磁盘约{audit['environment_check']['disk_free_bytes']/1e9:.3f} GB。

独立监督脚本仅调用已验收的run_jobs/WorkerBackend，增加首3检查与0.5秒进度更新，不新增求解逻辑。其SHA与用户授权范围保存在execution_authorization_audit.json。原runner和协议文件未改变。

## 首批失败事实

manifest首个待执行查询：K215_C / NR，x=(305,0,0)，query_id={failures[0]['query_id']}。

Gurobi在worker.py设置model.Params.LogFile时抛GurobiError 10013: Unable to write file。worker_stdout.log保留完整traceback及失败绝对路径。错误发生在add_recourse_block、模型导出和optimize之前，phase=BUILDING；尚未构建完整75810变量MILP，实际fixed-policy/RHS应用与模型残差均未能验收。objective、bound、gap、residual保持NULL；不得补零冒充结果。

license检查的日志路径也出现Failed to open log file警告，虽Env.start成功，license_precheck.log没有生成。两条失败日志绝对路径均含中文；Python写checkpoint成功。路径编码兼容是待核验线索，尚未独立证明根因。本阶段不尝试其他路径、不改变执行器、不再次启动Gurobi。

首批停止规则生效：1次调度/构建前初始化尝试、0次optimize、新精确标签0；首批第二/第三格与其余88格均未启动，共90格从未尝试。执行器墙钟{progress['cumulative_wall_clock_time']:.3f}秒，solver时间0秒，监督采样worker峰值RSS={progress['peak_observed_process_memory_bytes']} bytes。该RSS不是绝对峰值保证；冻结3/4 GB仍仅为Gurobi环境限制，不代表整个Python进程内存保证。

失败后用已测试的revoke命令追加撤销记录，当前授权false；原授权及撤销历史均保留。没有使用allow-retry-failed。未更改180秒、Threads1、3/4 GB或任何数值精度参数。

## 矩阵与可比较范围

完整计划仍为14×7=98格。policy_rhs_matrix.csv保留全部98个身份，7格精确历史复用、1格失败未认证、90格未尝试，覆盖率7/98=7.142857%。无重复或冲突认证标签。12个政策尚无同实例精确NR；K644_C与K644_T已有NR。K644_C只有NR和5个风险标签，缺R3_S75；K644_T只有NR，因此完整六风险+NR排序组为0。

不得将失败记录或不完整政策静默移除；完整目录worst set、margin、Kendall、strict reversal、tie transitions、预算/support比较和静态Catalog regret均为NULL/NOT_EVALUABLE。policy_pair_diagnostics.csv保留全部91个policy pair及不可比较原因，不能把NULL解释成没有翻转或没有Agent价值。

## 已有历史标签的局部描述（不是新pilot成果）

只有K644_C的5个风险–NR精确配对可描述。它们全部来自冻结历史复用，没有本轮新增结果。

{chr(10).join(columns)}

计划共84个风险–NR配对，当前仅5个可用；表内比例仅针对这5个历史配对，不用于14政策总体推断。L2/L3是否在新mixed policies上仍大量零损失、是否有独立最坏切换、变化是否有实际服务差距及Catalog是否稳定有优势，全部无法用本轮执行回答。

Catalog推荐严格读取原frozen_catalog_baseline.csv，不使用本轮/测试policy真实Q重算分数。catalog_regret.csv保留14个预定推荐，但全部regret=NULL，因为没有完整policy候选集认证。

## 文件完整性与后续边界

intent、worker错误packet、失败checkpoint、worker_stdout与progress均已保留。solver.log/MPS/primal/matrix不存在，属于本次失败事实，不能伪造文件。原worker错误packet在traceback输出前采集stdout哈希，故其中stdout为空文件旧哈希；父进程attempt_artifact_sha256记录最终stdout哈希，最终SHA256清单也记录真实字节。原packet没有改写；该问题必须纳入后续runner修复审查。

{len(source_snapshot)}个受保护既有V1、正式模型、冻结协议及preflight文件前后SHA一致。最终sha256_manifest.csv覆盖全部本轮执行产物、报告、监督/报告脚本及7格历史复用来源JSON/log。

下一步需要独立审查日志路径兼容及错误路径哈希时点，重新验收执行基础设施后再明确处理失败attempt的恢复授权。当前不修改受SHA绑定的runner、不自动补授权、不继续求解、不训练Agent，也不合并PR。此次阻断是执行基础设施失败，不能作为支持或反对configuration-aware Agent的实证结果。
'''
    (out/'oracle_pilot_execution_report.md').write_text(report,encoding='utf-8')
    (out/'offline_diagnostic_report.md').write_text('# 离线诊断可用性\n\n完整排序组=0；所有完整目录排名、翻转、worst switch、margin和Catalog regret均NOT_EVALUABLE。\n\n'+chr(10).join(columns)+'\n\n上述仅为已有K644_C历史复用配对，不是新pilot结果。完整数据及不可比较原因见results CSV与oracle_pilot_execution_report.md。\n',encoding='utf-8')
    paths={p for folder in (ctx.state,out) for p in folder.rglob('*') if p.is_file()}
    paths.update((Path(__file__),root/'scripts/supervise_frozen_oracle_pilot.py'))
    for q in ctx.queries:
        if q['cell_status']=='REUSE_CERTIFIED':paths.update((root/q['reuse_source_file'],root/q['reuse_log']))
    write_csv(out/'sha256_manifest.csv',[dict(path=str(p.relative_to(root)),sha256=digest(p)) for p in sorted(paths)])
    check(all(digest(root/r['path'])==r['sha256'] for r in read(out/'sha256_manifest.csv')),'Final artifact SHA mismatch')
    print(json.dumps({k:v for k,v in audit.items() if k.isupper()},indent=2));return 0


if __name__=='__main__':raise SystemExit(main())

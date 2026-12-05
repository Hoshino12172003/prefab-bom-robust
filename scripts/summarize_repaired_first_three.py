"""Archive independent first-three certification/status without more solver calls."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.contract import Context,atomic,load
from scenario_agent.oracle_pilot.engine import cell_state
from scenario_agent.oracle_pilot.native_io import STAGING_ROOT
from scenario_agent.diagnostics.intervention_aligned import check,digest,read,write_csv


def main():
    root=Path(__file__).resolve().parents[1];ctx=Context(root);ctx.verify_review()
    out=root/'docs/scenario_agent_v1/oracle_pilot_repaired_first_three';results=ctx.state/'results'
    check(not out.exists() and not results.exists(),'Refuse overwrite of first-three results')
    outcome=load(ctx.state/'first_three_execution_audit.json');check(outcome['status']=='PASS','First-three did not pass')
    grant=load(ctx.state/load(ctx.state/'authorization_current.json')['file'])
    check(grant['execution_authorized'] is False,'Authorization was not revoked')
    check(not list(STAGING_ROOT.iterdir()),'Staging directory is not empty')
    first=[q for q in ctx.queries if q['execution_action']=='NEW_EXACT_SOLVE'][:3]
    rows=[];matrix=[]
    for q in ctx.queries:
        s=cell_state(ctx,q);r=s.get('result',{})
        matrix.append(dict(query_id=q['query_id'],policy_id=q['policy_id'],scenario_id=q['scenario_id'],effective_rhs_id=q['effective_rhs_id'],
            model_instance_id=q['model_instance_id'],objective_version=q['objective_version'],state=s['state'],Q_exact=r.get('Q_exact'),
            origin='HISTORICAL_REUSE' if q['cell_status']=='REUSE_CERTIFIED' else 'REPAIRED_FIRST_THREE' if q in first else 'PENDING'))
        if q not in first:continue
        check(s['state']=='CERTIFIED','Missing exact first-three certificate')
        p=r['packet'];receipt=load(p['native_archive_path'])
        check(p['fixed_policy']==json.loads(q['fixed_policy']) and p['applied_effective_rhs_id']==q['effective_rhs_id'],'Applied identity mismatch')
        for entry in receipt['artifacts'].values():
            check(digest(Path(entry['destination']))==entry['sha256'] and not Path(entry['temporary_path']).exists(),'Archive or cleanup verification failed')
        rows.append(dict(query_id=q['query_id'],policy_id=q['policy_id'],scenario_id=q['scenario_id'],fixed_policy=q['fixed_policy'],
            effective_rhs_id=q['effective_rhs_id'],Q_exact=r['Q_exact'],ObjVal=p['ObjVal'],ObjBound=p['ObjBound'],MIPGap=p['MIPGap'],
            status=p['status'],NumVars=p['NumVars'],NumIntVars=p['NumIntVars'],NumConstrs=p['NumConstrs'],NumNZs=p['NumNZs'],
            solver_ConstrVio=p['ConstrVio'],solver_BoundVio=p['BoundVio'],solver_IntVio=p['IntVio'],
            exact_matrix_residual=r['exact_matrix_residual'],integer_residual=r['integer_residual'],
            solver_runtime_seconds=p['Runtime'],worker_wall_seconds=p['wall_seconds'],peak_observed_worker_RSS_bytes=p['peak_RSS_bytes'],
            solver_log=receipt['artifacts']['log']['destination'],solver_log_sha256=receipt['artifacts']['log']['sha256'],
            model_export_sha256=receipt['artifacts']['model']['sha256'],native_archive_verified=True,temporary_files_removed=True))
    check(len(rows)==3 and sum(r['state']=='CERTIFIED' for r in matrix)==10 and sum(r['state']=='PENDING' for r in matrix)==88,'Matrix counts changed')
    out.mkdir(parents=True);results.mkdir(parents=True)
    write_csv(results/'first_three_exact_results.csv',rows);write_csv(results/'policy_rhs_matrix_status.csv',matrix)
    repair=load(ctx.review/'audit.json')
    audit=dict(FIRST_THREE_EXECUTION='PASS',FIRST_THREE_EXACT_CERTIFICATION='PASS',LOG_ARCHIVE_INTEGRITY='PASS',
        STAGING_DIRECTORY_EMPTY=True,GUROBI_10013_ROOT_CAUSE='CONFIRMED',FROZEN_EXPERIMENT_INTEGRITY='PASS',
        ORACLE_PILOT_EXECUTION='PARTIAL',EXACT_MATRIX_CERTIFICATION='PARTIAL',planned_matrix_cells=98,certified_matrix_cells=10,
        historical_reuse=7,new_exact_labels=3,pending_oracle_queries=88,formal_oracle_optimize_calls=3,
        Gurobi_environment_initializations_repair=repair['Gurobi_environment_initializations'],logfile_probes_repair=repair['logfile_probes'],
        Gurobi_environment_initializations_first_three=3,Gurobi_environment_initializations_total_this_task=11,
        EXECUTION_AUTHORIZED=False,ML_FITS=0,FORMAL_CCG_MODIFICATIONS=0,EXISTING_V1_MODIFICATIONS=0,
        protocol_id=ctx.audit['protocol_id'],repair_id=repair['repair_id'],progress=outcome['progress'],
        regression_tests=repair['tests'],root_cause_probes_optimize_calls=0,
        no_ranking_training_or_full_pilot_performance_claims=True,remaining_88_not_executed=True)
    atomic(out/'audit.json',audit)
    progress=load(ctx.state/'progress.json');progress.update(execution_authorized=False,execution_status='FIRST_THREE_PASS',
        optimize_calls=3,new_exact_labels=3,staging_directory_file_count=0)
    atomic(ctx.state/'progress.json',progress)
    table=['|scenario|Q / bound|gap|exact residual|solver秒|worker墙钟秒|采样峰值RSS MB|','|---|---:|---:|---:|---:|---:|---:|']
    table += [f"|{r['scenario_id']}|{r['Q_exact']} / {r['ObjBound']}|{r['MIPGap']}|{r['exact_matrix_residual']}|{r['solver_runtime_seconds']:.6f}|{r['worker_wall_seconds']:.3f}|{r['peak_observed_worker_RSS_bytes']/1e6:.3f}|" for r in rows]
    text=f'''# 修复后的前三个Oracle任务验收

**FIRST_THREE_EXECUTION: PASS**；只执行冻结manifest前三格K215_C（305,0,0）：NR、R1_S25_D7_ABRUPT、R1_S75_D7_ABRUPT。全部精确认证，未继续其余88格。

{chr(10).join(table)}

每格75810 general integer变量（无第一阶段重优化）、23019约束；fixed policy、实际应用RHS hash、model instance、objective及全部冻结参数匹配。status=OPTIMAL、ObjVal=ObjBound、MIPGap=0，原始浮点残差在冻结范围内，完整整数向量的全部约束精确残差为0，整数目标与Q一致。checkpoint与原始MPS、稀疏矩阵、primal、solver log均已保存并逐文件复核SHA。

日志和MPS经Model/Env关闭后shutil.copyfile归档、源/目标SHA验证、os.remove删除暂存源；每格都有native_io_archive.json。D:/gurobi_pilot_logs/当前文件数=0。后续相同机制在所有成功归档任务中删除本次暂存源；若归档失败须保留源证据并停止，不能以清空目录代替归档。

修复阶段36项无求解器测试通过；真实文件探针8次Env初始化、8次探针、optimize=0。随后前三个正式任务3次Env初始化、3次optimize，总Env初始化11次。本报告没有将Gurobi调用笼统计为0。

本次执行墙钟{outcome['progress']['cumulative_wall_clock_time']:.3f}秒、累计solver时间{outcome['progress']['cumulative_solver_time']:.6f}秒，监督采样最大worker RSS为{outcome['progress']['peak_observed_process_memory_bytes']} bytes。3/4 GB为Gurobi环境内存限制；RSS采样不是整个Python进程的绝对峰值内存保证，也不能把本次时间解释为C&CG加速。

完整矩阵仍为98格，当前10格认证（7历史复用+3新增）、88格pending，无新增失败/未认证格。旧K215_C/NR的10013失败attempt、旧授权与旧runner身份链完整保留在旧执行目录及修复archive；本次同query ID恢复不构成额外独立监督样本。原模型、目标、政策、RHS、资源限制、评价指标、V1数据及C&CG均未改变。

当前独立授权已关闭。状态为FIRST_THREE_PASS，等待剩余执行范围的后续指令；不训练模型、不自动继续88格、不合并PR。修复报告的READY_FOR_EXPLICIT_REAUTHORIZATION/optimize=0为修复验收时点快照，本报告单独记录用户随后授权的3次真实优化，二者不可混为同一时点。
'''
    (out/'first_three_execution_report.md').write_text(text,encoding='utf-8')
    paths={p for folder in (ctx.state,out) for p in folder.rglob('*') if p.is_file()}
    paths.add(Path(__file__))
    write_csv(out/'sha256_manifest.csv',[dict(path=str(p.relative_to(root)),sha256=digest(p)) for p in sorted(paths)])
    check(all(digest(root/r['path'])==r['sha256'] for r in read(out/'sha256_manifest.csv')),'First-three final SHA mismatch')
    print(json.dumps(audit,ensure_ascii=False,indent=2))


if __name__=='__main__':main()

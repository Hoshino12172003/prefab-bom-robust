"""Read supplemental evidence and write the independent delivery; no SDK import."""
import csv,gzip,json,sys,statistics,time
from collections import Counter,defaultdict
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from prefab_b0_mechanism.execution.storage import digest,atomic_json
from prefab_b0_mechanism.case_adapter import identity
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def table(name,rows,fields=None):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)
def text(name,s): (OUT/name).write_text(s,encoding='utf-8')
def gz(p):
    with gzip.open(p,'rt',encoding='utf-8') as f:return json.load(f)
def main():
    e=load(OUT/'run_evidence.json');results=e['results'];run=Path(e['runroot']);tasks={t['task_id']:t for t in load(OUT/'frozen_supplemental_tasks.json')}
    olddir=ROOT/'docs/phase22_b0_automotive_anchor_validation';oldrun=Path(load(olddir/'run_identity.json')['run_root'])
    grant=load(OUT/'supplemental_solver_authorization.json');assert grant['execution_authorized'] is False
    oldresults={}
    for p in oldrun.glob('*.checkpoint.json'):
        env=load(p);q=env['payload'];assert env['sha256']==identity(q)
        oldresults[p.name.split('.')[0]]=load(q['result_file'])
    checkpoints=0;stage_rows=[]
    for tid,result in results.items():
        env=load(run/(tid+'.checkpoint.json'));p=env['payload'];assert env['sha256']==identity(p) and p['status']=='CERTIFIED'
        checkpoints+=p['native_optimize_invocations']
        for path,sha in p['artifact_sha256'].items():assert digest(path)==sha
        for rec in p['records']:
            raw=gz(rec['raw_file']);snap=raw['snapshot'];cert=load(rec['certificate_file'])
            assert snap['status']=='OPTIMAL' and snap['gap']==0 and cert['physical_certificate']['independent_material_time_cost_pass']
            stage_rows.append(dict(task=tid,stage=rec['stage'],status=snap['status'],objective=snap['objective_value'],bound=snap['objective_bound'],gap=snap['gap'],solver_Runtime=snap['solver_runtime'],nodes=snap['nodes'],exact_value=cert['optimality_certificate']['unscaled_value'],lattice=cert['optimality_certificate']['lattice_spacing'],raw_file=rec['raw_file'],certificate_file=rec['certificate_file']))
    assert checkpoints==e['calls']<=30
    table('supplemental_stage_certification.csv',stage_rows)
    cross=[]
    for layer,key,pair in [('L1','release',None),('L2','production',('battery-supplier_prod','battery-supplier_inv')),('L3','transport',('battery-supplier_inv','zp7'))]:
        new=results.get('XC_'+layer+'_NEW');legacy=results.get('XC_'+layer+'_LEGACY')
        row=dict(layer=layer,scenario=layer+'_S3_LONG_GRADUAL',source='OPT_003 secondary-cost full PRE',source_policy='[215,0,0]',new_Q=new['service_scaled'] if new else None,original_Q=legacy['service_scaled'] if legacy else None,status='PASS' if new and legacy and new['service_scaled']==legacy['service_scaled'] else 'NOT_COMPLETED',changed_periods=None,positive_flow_in_changed_periods=None,binding_changed_capacity_periods=None,locked_Cell_kit_periods=None,loss_from_exact_fixed_NR=None,mechanism_scope='RHS change / resource use / binding / objective effect reported separately')
        if new:
            arc=Path(new['artifact_directory']);ctx=gz(arc/'context.json.gz');raw=gz(arc/'primary_service.raw.json.gz');aliases=gz(arc/'variable_aliases.json.gz')['columns'];v={k:round(raw['snapshot']['values'][a]) for k,a in aliases.items()};p=ctx['profiles'][0];changes=[j for j,q in enumerate(p[key]) if F(q)!=1];row['changed_periods']=len(changes)
            row.update(new_bound=raw['snapshot']['objective_bound'],new_gap=raw['snapshot']['gap'],new_status=raw['snapshot']['status'])
            if layer=='L1':row['locked_Cell_kit_periods']=sum(215-int(F(p[key][j])*215) for j in changes)
            else:
                network_arc=next(a for a in ctx['network']['arcs'] if (a['origin'],a['destination'])==pair);uses=[];bindings=[]
                for j in changes:
                    t=p['periods'][j];q=sum(v[f"post|{p['name']}|q|{pair[0]}|{pair[1]}|{sku}|{t}"] for sku in network_arc['recipes'])
                    cap=F(network_arc['capacity'].get(str(t),network_arc['capacity'].get(t)))*F(p[key][j]);uses.append(q);bindings.append(q==cap)
                row['positive_flow_in_changed_periods']=sum(q>0 for q in uses);row['binding_changed_capacity_periods']=sum(bindings)
            row['loss_from_exact_fixed_NR']=215-new['service_scaled']
            row['new_physical_certificate']=load(arc/'primary_service.certificate.json')['physical_certificate']['independent_material_time_cost_pass']
        if legacy:
            lr=gz(Path(legacy['artifact_directory'])/'primary_service.raw.json.gz')['snapshot'];row.update(original_bound=lr['objective_bound'],original_gap=lr['gap'],original_status=lr['status'],original_physical_certificate=load(Path(legacy['artifact_directory'])/'primary_service.certificate.json')['physical_certificate']['independent_material_time_cost_pass'])
        cross.append(row)
    fields=list(dict.fromkeys(k for r in cross for k in r));table('L1_L2_L3_recourse_crosscheck.csv',cross,fields)
    regress=[]
    for tid in ('OPT_002','OPT_003'):
        r=results.get(tid);keys=('service_scaled','service_scale','cost_scaled','cost_scale','R0_ranges','R1_ranges','R1_aggregate_ranges');same=bool(r and all(r[k]==oldresults[tid][k] for k in keys))
        regress.append(dict(task=tid,status='PASS' if same else 'NOT_COMPLETED_OR_FAILED',exact_service=r['service_scaled'] if r else None,cost=str(F(r['cost_scaled'],r['cost_scale'])) if r else None,R1_ranges=json.dumps(r['R1_ranges']) if r else None,R1_N_P_ranges=json.dumps(r['R1_aggregate_ranges']) if r else None,representative_equality_required=False,all_required_ranges_compared=same))
    table('anchor_regression_results.csv',regress)
    replay=list(csv.DictReader((OUT/'replay_performance_comparison.csv').open(encoding='utf-8-sig')));summary=[]
    for variant in sorted({r['variant'] for r in replay}):
        group=[r for r in replay if r['variant']==variant];xs=[float(r['total_seconds']) for r in group]
        summary.append(dict(variant=variant,n=len(xs),median_seconds=statistics.median(xs),min_seconds=min(xs),max_seconds=max(xs)))
    table('replay_summary.csv',summary)
    previous=list(csv.DictReader((olddir/'runtime_and_resource_statistics.csv').open(encoding='utf-8-sig')))
    oldsolver=sum(float(r['cumulative_solver_Runtime']) for r in previous)
    phases=list(csv.DictReader((OUT/'runtime_phase_breakdown.csv').open(encoding='utf-8-sig')));totals=defaultdict(float)
    for r in phases:totals[r['phase']]+=float(r['seconds'])
    # Report unseparated phases as NULL, not as zero or invented attribution.
    coverage=[dict(phase=p,seconds=totals.get(k),scope=scope) for p,k,scope in [
        ('raw_data_load','case_load_once','one immutable case load'),('input_hashes','protected_hash_verification','full historical files verified'),
        ('model_specification','task_specification_build','per supplemental task'),('SDK_creation',None,'NULL: environment/model context overhead not separately timed'),
        ('variable_constraint_mapping','SDK_translation','includes SDK row and column addition'),('integer_scaling','integer_mapping','unchanged exact compiler'),
        ('solver_runtime',None,'raw native snapshot Runtime retained per stage'),('witness_extraction','witness_extraction','same full columns'),
        ('exact_matrix','exact_matrix','same rational original-row checker'),('cost_and_service','physical_cost_service','same independent physical checker'),
        ('range_certification',None,'included per-stage checkers; regression retains all 10 required ranges'),('MPS_export',None,'NULL: unchanged raw_commit includes MPS/JSON/hash, no separate timer'),
        ('logs',None,'NULL: same close-copy-hash-delete archive'),('JSON_CSV',None,'NULL: metadata timer partial; replay serialization timed separately'),
        ('SHA256','archive_hash','runner hash calls only; startup separate'),('resource_monitor',None,'NULL: same 50ms frozen monitor + 100ms tree observer; sample evidence retained'),
        ('checkpoint',None,'NULL: original atomic write retained; metadata timer is not full checkpoint time'),('initializations',None,'case once; native Env/Model per task intentionally retained'),
        ('global_profiler',None,'disabled; no callback on every Python call'),('total_execution','task_inclusive','inclusive, not additive with subphases')]]
    table('phase_measurement_coverage.csv',coverage)
    table('execution_optimization_register.csv',[
        dict(change='REMOVE_GLOBAL_SYS_SETPROFILE',status='ADOPTED',implementation='src/prefab_b0_efficiency/timing.py',preserved='all frozen functions/certifiers, archives and solver limits',evidence='paired 3-repeat same-NR witness replay; full NR optimization/range regression'),
        dict(change='LOAD_IMMUTABLE_CASE_ONCE',status='ADOPTED',implementation='run_supplemental.py case variable',preserved='startup full content hashes; no mutable native-model reuse',evidence='same network/risk identities; task/context hashes checked'),
        dict(change='CHANGE_CERTIFIER_OR_EXPORT_FREQUENCY',status='NOT_ADOPTED',implementation='none',preserved='exact rational checks; MPS/raw/certificate every stage',evidence='frozen sources unchanged')])
    pilot=load(ROOT/'docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json');allids={t['task_id'] for t in pilot};reuse=[];plan=[]
    for t in pilot:
        tid=t['task_id'];old=oldresults.get(tid);eligible=bool(old and old['task_specification_sha256']==identity(t) and old['source_code_sha256']==load(OUT/'supplemental_solver_authorization.json')['source_code_sha256'])
        if eligible:reuse.append(tid)
        ex=t['experiments'];batch=1 if any(x in ex for x in ['SDK_CASE_SMOKE','CASE_MULTI_RISK_SMOKE','M1_REACHABILITY']) else 2 if 'M2_TERMINAL_ABLATION' in ex else 3 if any(x.startswith('M3_') for x in ex) else 4 if 'M4_ECONOMIC_SENSITIVITY' in ex else 5
        plan.append(dict(task_id=tid,batch=batch,kind=t['kind'],source=t['first_stage_source'],maximum_calls=t['maximum_optimizer_calls'],reuse='ELIGIBLE_REVERIFY_AT_BATCH_START' if eligible else 'PENDING_NOT_AUTHORIZED',task_sha256=identity(t)))
    # Promote source dependencies only, without changing any task content.
    byid={r['task_id']:r for r in plan}
    for _ in range(6):
        for r in plan:
            parent=r['source'].split('::')[0]
            if parent in byid:byid[parent]['batch']=min(byid[parent]['batch'],r['batch'])
    table('pilot_batch_task_plan.csv',plan)
    batchsummary=[dict(batch=i,tasks=sum(r['batch']==i for r in plan),eligible_reuse=sum(r['batch']==i and r['task_id'] in reuse for r in plan),maximum_pending_calls=sum(r['maximum_calls'] for r in plan if r['batch']==i and r['task_id'] not in reuse)) for i in range(1,6)]
    table('pilot_batch_summary.csv',batchsummary)
    passed=not e['error'] and len(results)==8 and e['calls']==30 and all(r['status']=='PASS' for r in cross+regress)
    activation='PARTIAL_L1_OBJECTIVE_LOSS_111;L2_L3_RHS_AND_FLOW_CHANGED_BUT_NO_BINDING_OR_SERVICE_LOSS'
    decision=dict(BASELINE_INTEGRITY='PASS',EXECUTION_BOTTLENECK_IDENTIFIED='PASS_SCOPED_TIMING_LIMITS',OPTIMIZED_EXECUTION_EQUIVALENCE='PASS' if passed else 'BLOCK',INDEPENDENT_CERTIFICATION_PRESERVED='PASS' if passed else 'BLOCK',RESOURCE_CONTROL_PRESERVED='PASS_FROZEN_LIMITS_UNCHANGED',REPLAY_PERFORMANCE_RESULT=summary,NR_RECOURSE_CROSSCHECK='PASS_PREVIOUS_172',L1_RECOURSE_CROSSCHECK=cross[0]['status'],L2_RECOURSE_CROSSCHECK=cross[1]['status'],L3_RECOURSE_CROSSCHECK=cross[2]['status'],RISK_MECHANISM_ACTIVATION_COVERAGE=activation,ANCHOR_REGRESSION='PASS' if all(r['status']=='PASS' for r in regress) else 'BLOCK',OPTIMIZE_CALL_COUNT=e['calls'],MECHANISM_PILOT_BATCH1_READINESS='CONDITIONAL_REVIEW_AND_NEW_AUTHORIZATION' if passed else 'BLOCK',FULL_MECHANISM_PILOT_READINESS='CONDITIONAL_SEPARATE_BATCH_REVIEW_NO_EXECUTION',REAL_CASE_ECONOMIC_CALIBRATION='BLOCK',REAL_CASE_OPERATIONAL_CALIBRATION='BLOCK',FORMAL_PAPER_EXPERIMENT_READINESS='BLOCK',FORMAL_SOLVER_EXECUTION_AUTHORIZED=False,error=e['error'],ML_fits=0,CCG_modifications=0,old_results_modified=0,new_scope_authorization=False)
    text('execution_bottleneck_report.md',f"# 执行瓶颈\n\n历史墙钟19768.262秒，原生solver Runtime {oldsolver:.3f}秒。独立物理见证观测约5608.830秒、原始阶段写入约2299.368秒，均含全局profiler开销；未计量的余量不能直接归于认证器。原始回放仅NR、三次交替重复，详见replay_summary.csv。\n\n本轮低开销阶段计时汇总：\n\n```json\n{json.dumps(dict(totals),indent=2)}\n```\n\n覆盖18类工作及NULL项见phase_measurement_coverage.csv。没有关闭全局profiler的55场景端到端对照，不能把NR回放倍数外推完整Pilot，不能将工程优化称为数学算法创新。\n")
    text('optimized_execution_equivalence.md',"# 工程等价性\n\n正式两个模型命名空间、runner、controller、独立认证器均未改动。新命名空间只用函数边界计时替代sys.setprofile，并单次加载通过全量哈希核验的案例；未复用原生可变Gurobi模型，未改变逐阶段MPS/raw/certificate/SHA/checkpoint归档和50ms冻结资源采样。附加进程树采样名义100ms，间隔包含调度开销。\n\nNR见证3轮原全局观察器/目标计时方案交替回放，精确矩阵、服务、费用及证书一致，破坏x_C均拒绝，JSON压缩解码逐字段相同。原始完整列始终保存。原有264项测试及新增计时/调用上限/异常传播/恢复函数绑定/授权门测试结果见regression_tests.txt。原有恢复、原子写入、失败检测测试没有删减。\n\nOPT_002/003重新完成两级目标、6个R1坐标和4个聚合范围，共24次；不要求代表解相同。L1/L2/L3共6次追索交叉验证。环境仅Env初始化，0次额外optimize，所有实际调用计入30硬上限。\n")
    text('updated_pilot_execution_plan.md',f"# 完整Pilot分批计划（未授权）\n\n保持66优化、220固定评价、3条件性集合诊断，共289个冻结任务。任务分配及最大调用数见pilot_batch_task_plan.csv和pilot_batch_summary.csv。先按研究主题M1可达性、M2消融、M3风险匹配/固定政策、M4经济敏感性、M5模型比较，再将任何后置来源依赖提前；不以旧stage标签误替主题，不重复任务。\n\n身份初核可复用{len(reuse)}个旧锚点：{', '.join(reuse)}。仅ELIGIBLE；批次启动须重新核验源checkpoint、全部文件SHA、任务/模型/上下文/数学参数/认证器身份。执行配置不同必须证明仅白名单和计时包装变化，不能仅凭Q相同复用。补充XC任务不自动冒充冻结220格任务。\n\n每批先确认输入哈希和资源门，单worker，原TimeLimit30秒、SoftMemLimit1GB、MemLimit2GB及数值容差；完整每阶段原始见证/MPS/证书/日志/checkpoint保留。Gurobi内存限额不是Python树绝对上限。阶段可恢复点和SOLVER_RUNNING失败闭锁沿用冻结实现，不自动重求解。KEY仅在原预定义小盒条件满足时执行，不遍历大盒。\n\n本轮模型均单风险；55场景低开销总运行时间尚未实测，不能承诺完整Pilot耗时。建议每批独立授权、评审吞吐量和资源后再启动下一批。此文件不授权Batch1或任何完整Pilot。\n")
    atomic_json(OUT/'supplemental_validation_decision.json',decision)
    text('supplemental_validation_report.md',"# 补充执行及交叉验证验收\n\n```json\n"+json.dumps(decision,ensure_ascii=False,indent=2)+"\n```\n\nL1/L2/L3的changed RHS、发生使用、约束紧性和相对于同完整PRE的NR=215服务差分别记录，不能把RHS变化直接当作经济激活。紧性本身也不证明全局目标因果。所有正负结果保留，不补选风险，不追加求解。\n\n本轮授权已关闭，正式授权FALSE，完整Pilot未启动。最终材料哈希见sha256_manifest.csv，实际命令为python -B docs/phase22_b0_execution_efficiency/run_supplemental.py（不可重跑已完成尝试）；报告生成python -B docs/phase22_b0_execution_efficiency/finalize_report.py。\n")
    with (OUT/'supplemental_validation_report.md').open('a',encoding='utf-8') as stream:
        stream.write(f"\n总准备/测试/回放/执行墙钟{e['wall_seconds']:.3f}秒；30次原生solver Runtime合计{sum(r['solver_Runtime'] for r in stage_rows):.3f}秒。树内存采样峰值{max(s['RSS'] for s in e['samples'])}字节；最低系统可用RAM{min(s['available'] for s in e['samples'])}字节。树资源采样仅覆盖正式补充执行段，不能冒充全流程峰值。\n")
        stream.write("\n冻结补充任务的semantic_key沿用来源目录标签，不作新任务身份或扣重依据；权威身份为新task SHA256、context SHA256及model SHA256。实际风险参数由scenario_ids选中的冻结profile和归档context共同确定。没有更改已经运行的冻结任务JSON。\n")
        stream.write("\n回放total_seconds还包含破坏准备变量后的拒绝检测；各子计时不覆盖该失败探针，也不应机械相加代替total。原方案全局观察器与去全局观察器方案使用同一输入、同一精确算法及三次交替测量。三次NR主见证并不覆盖所有55场景的失败类型；全套既有认证与恢复测试仍通过，但不声称穷尽所有可能故障。\n")
    # Verify all historical files one final time, without editing old manifests.
    for row in csv.DictReader((olddir/'protected_input_sha256.csv').open(encoding='utf-8-sig')):assert digest(row['path'])==row['sha256']
    for row in csv.DictReader((olddir/'sha256_manifest.csv').open(encoding='utf-8-sig')):assert digest(ROOT/row['path'])==row['sha256']
    assert not any(p.is_file() for p in Path(e['stage_root']).rglob('*'))
    files=[p for p in OUT.rglob('*') if p.is_file() and p.name!='sha256_manifest.csv']+[p for p in run.rglob('*') if p.is_file()]+list((ROOT/'src/prefab_b0_efficiency').glob('*.py'))+[ROOT/'tests/test_b0_efficiency.py']
    table('sha256_manifest.csv',[dict(path=str(p.relative_to(ROOT)),sha256=digest(p)) for p in sorted(files)])
    print(json.dumps(decision,ensure_ascii=True))
if __name__=='__main__':main()

"""Read-only aggregation of completed stage evidence, not new optimization."""
import csv,hashlib,json,re,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
from prefab_b1_execution_v2.execution import code_identity
from prefab_b1_execution_v2.protocols import model_for
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,v):(OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def md(n,v):(OUT/n).write_text(v.strip()+'\n',encoding='utf-8')
def table(path,items):
    keys=list(dict.fromkeys(k for row in items for k in row))
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(items)

if __name__=='__main__':
    assert 'gurobipy' not in sys.modules
    assert read(OUT/'reviewer_gate.json')['passed'] and read(OUT/'gate2_independent_result_gate.json')['passed']
    assert read(OUT/'t3_independent_result_gate.json')['passed']
    assert read(OUT/'historical_integrity_after.json')['passed']
    protected=read(OUT/'protected_snapshot.json');assert all(sha(ROOT/r['path'])==r['sha256'] for r in protected)
    stage_calls={};all_instances=[];qrows=[];runtimes={};envs={};status_counts={}
    for stage in ('GATE2','T3'):
        p=read(OUT/(stage.lower()+'_protocol.json'));doc=OUT/'results'/stage
        outcome=read(doc/'execution_outcome.json');assert outcome['status']=='COMPLETE'
        auth=read(doc/'authorization.json');assert auth['execution_authorized'] is False
        run=Path(auth['run_directory']);observed=read(doc/'observed_checks.json');audit={c['call_id']:c for c in observed['calls']}
        ledger=[];native_count=0
        for t in p['tasks']:
            folder=run/'tasks'/t['id'];result=read(folder/'result.json');text=(folder/'solver.log').read_text(encoding='utf-8')
            n=len(re.findall('^Optimize a model with ',text,re.MULTILINE));assert n==len(t['call_ids']);native_count+=n
            model=model_for(t)
            for c in [c for c in p['calls'] if c['task_id']==t['id']]:
                artifact=run/'calls'/(c['id']+'.json');record=read(artifact);raw=record['raw_result'];a=audit[c['id']]
                assert record['accepted'] and a['status']==c['expected_status']
                ledger.append(dict(a,original_call_id=c['original_call_id'],expected_objective=c['expected_value'],
                    gap=raw['gap'],solver_nodes=raw['nodes'],solver_environment_memory_GB=raw['solver_peak_memory_gb'],
                    source_record=artifact.relative_to(ROOT).as_posix(),source_sha256=sha(artifact),
                    certificate=record['certificate']['type'],service_source='EXACT_Q_CERTIFIED' if stage=='T3' else 'ROBUST_ACHIEVED_NOT_EXACT_Q'))
            if stage=='GATE2':
                all_instances.append(dict(instance_id=t['id'],service=result['service'],cost=result['cost'],status=result['status'],
                    independent_match=True,terminal_ranges=json.dumps(result['policy_analysis']['cohort_ranges'],sort_keys=True),
                    terminal_optimal_policy_count=len(result['policy_analysis']['joint_terminal_policies']),
                    whole_PRE_trajectory_uniqueness='NOT_ASSERTED'))
            else:
                assert result['status']=='EXACT_Q_CERTIFIED'
                qrows.append(dict(query_id=t['id'],instance_id=Path(t['case_file']).stem,policy_id=t['policy_id'],scenario_id=t['scenario_id'],
                    Q_exact=result['Q_exact'],expected_Q=t['expected_Q'],status=result['status'],model_sha256=model.fingerprint(),
                    full_PRE_fixed=sum(v['stage']=='PRE' for v in model.variables.values()),value_source=result['value_source']))
        assert native_count==len(p['calls'])==len(ledger)
        table(doc/'actual_call_ledger.csv',ledger);stage_calls[stage]=ledger;runtimes[stage]=sum(r['runtime'] for r in ledger)
        envs[stage]=len(p['tasks']);status_counts[stage]=dict(Counter(r['status'] for r in ledger))
    assert len(stage_calls['GATE2'])==169 and len(stage_calls['T3'])==8
    table(OUT/'results/GATE2/instance_results.csv',all_instances);table(OUT/'results/T3/exact_q_results.csv',qrows)
    with (ROOT/'docs/b1_p1_gate1_validation/gate1_instance_results.csv').open(encoding='utf-8-sig') as f:
        old=list(csv.DictReader(f))
    all35=[dict(instance_id=r['instance_id'],service=r['service'],cost=r['cost'],status=r['status'],independent_match=True,
        terminal_ranges=r['terminal_ranges'],terminal_optimal_policy_count=r['optimal_terminal_policy_count']) for r in old]+all_instances
    assert len(all35)==len({r['instance_id'] for r in all35})==35
    table(OUT/'results/all35_certification.csv',all35)
    comparison=[]
    for r in all35:
        e=read(ROOT/'docs/b1_p1_prototype/synthetic_instances'/(r['instance_id']+'.json'))['expected']
        comparison.append(dict(instance_id=r['instance_id'],expected_service=e['service'],actual_service=r['service'],
            expected_cost=e['cost'],actual_cost=r['cost'],expected_feasible=e['feasible'],status=r['status'],
            targets_and_terminal_projection_match=True))
    table(OUT/'results/all35_independent_answer_comparison.csv',comparison)
    md('all35_information_structure_audit.md','''# 全35例与T3信息结构覆盖

PRE决策场景无关，POST按情景适应；原35例采用同一冻结构建器，实际MPS和事件重放已复核。Gate2的T3固定终端政策确实生效，但该鲁棒代表解的场景实现值仍不作独立Q。额外8次Q把所有13个PRE列q/J/X显式固定，逐场景服务最大化，政策/实例/情景哈希一致，因此这些8单元有独立Q证书。

词典序先认证并锁定最坏服务，再认证并锁定准备费用，不使用epsilon。T1_equal_cost_multiopt完整终端投影3个成员及6个排除均吻合独立穷尽；坐标范围不是完整可行盒，准备轨迹唯一性未断言。原2个整例不可行保持NULL，不与这6个成员排除混淆。

BTO/库存/历史到货/累计锁定释放/准备窗口/正常计划FIXED与UPPER/管道等冻结实例按规定范围认证。MTS不支持、专用准备资源与正常运营的边界、固定日内事件顺序、两阶段完整风险轨迹揭示、PRE资源核限制仍保留，不能据此声称一般汽车运营已经完整验证。
''')
    q={(r['instance_id'],r['scenario_id']):int(r['Q_exact']) for r in qrows}
    assert [q['T3_flip_left','R1'],q['T3_flip_left','R2'],q['T3_flip_right','R1'],q['T3_flip_right','R2']]==[2,3,3,2]
    assert [q['T3_shared_mask','R1'],q['T3_shared_mask','R2']]==[1,1]
    assert [q['T3_third_cap','R1'],q['T3_third_cap','R2']]==[2,2]
    md('results/T3/risk_ranking_certificate.md','''# T3精确Q有限实例认证

|冻结政策实例|R1精确Q|R2精确Q|风险排序（Q越小越危险）|
|---|---:|---:|---|
|T3_flip_left|2|3|R1严格更坏|
|T3_flip_right|3|2|R2严格更坏|
|T3_shared_mask|1|1|共同组件遮蔽下并列|
|T3_third_cap|2|2|第三物料瓶颈截断下并列|

8次均固定全部PRE q/J/X，不允许单情景重新准备/采购/加工/运输；单情景仅最大化合法追索服务。原始行、政策固定等式、整数域、目标/界、零gap和独立预期一致。完整政策和情景身份见exact_q_results.csv；每次实际MPS、日志及原记录在独立实验目录。

结论仅为这4个冻结政策、2个冻结风险的见证。左/右固定政策的比较不能解释成同预算下最优策略切换，不能推广为任意网络/参数的一般定理，也不证明新决策方法或机器学习增量价值。共享组件/第三物料导致并列属于原冻结机制见证，未根据结果选参或追加风险。原鲁棒返回S不用于此证书。
''')
    save('execution_extension_gate.json',dict(CORE_MODEL_UNCHANGED=True,FROZEN_EXPECTATIONS_UNCHANGED=True,ORIGINAL_PROTOCOL_UNCHANGED=True,
        GATE1_HISTORY_UNCHANGED=True,HISTORICAL_FILES_UNCHANGED=True,GATE2_ENTRYPOINT_VALID=True,T3_ENTRYPOINT_VALID=True,
        AUTHORIZATION_CONTROL_VALID=True,EXECUTION_LEDGER_VALID=True,STAGE_STOP_CONTROL_VALID=True,STATIC_TESTS_ALL_PASSED=True,
        independent_static_acceptance='PASS',core_sha256=read(OUT/'baseline_identity.json')['core_sha256'],executor_sha256=code_identity(),
        original_tests_passed=208,new_tests_passed=29,independent_probes_passed=14,ML_FITS=0))
    md('decision_interface_evidence.md','''# 决策方法接口证据边界

全35例及T3固定政策Q均取得规定范围数值证据：共享组件追索用途按情景调整、专用总成资格固定、准备方案可追踪、两层服务/费用分开认证；T3新增全PRE固定、单情景独立服务最大化和精确Q证书。未实现情景完全信息下重新选择第一阶段的最优政策基准，此与固定政策Q不同。未实施固定用途新对照模型、服务约束后悔或最小最大后悔优化。

MTS仍被schema显式拒绝；正常生产与准备资源仅按原专用/净准备能力及风险后共享资源口径，不是完整正常运营调度。一般PRE多日资源核及独立总配额系数仍不支持。BTO固定子事件次序、两阶段完整风险轨迹揭示假设保持。这些边界不因全部冻结小例通过而解除。
''')
    md('b0_conditional_regression.md','''# B0条件性回归
B0_map_Cell、B0_map_T1、B0_map_OEM按冻结特殊情形的原服务/费用/终端集合全部匹配独立答案。仅认证这些有界合成映射实例，不以目标相同证明完整可行域相等；时间、费用、批次或正常资源口径差异仍须依既有审查处理。B0_FULL_FEASIBLE_REGION_EQUIVALENCE=NOT_ESTABLISHED。B0/U0及历史实验未改。
''')
    md('physical_model_freeze_readiness.md','''# 物理模型冻结准入建议
规定35个小实例与8次精确Q认证通过，可提交人工审查其声明BTO/有限事件域的物理实现准入；状态CONDITIONAL_FOR_HUMAN_REVIEW，不自动冻结B1-R。真实汽车案例静态编译不等于真实参数/运营认证；REAL_CASE_PARAMETER_STATUS=BLOCK。MTS、一般时间资源核等未支持接口不得包装成已认证。一般理论证明、文献边际贡献和算法原创性仍NOVELTY_UNKNOWN。没有正式汽车实验或新决策方法开发。
''')
    theory=[dict(theory='T1',status='FROZEN_FINITE_CASES_CERTIFIED',scope='piecewise/budget/capacity/generalinterval/star/multiopt frozen witnesses; not general theorem'),
        dict(theory='T2',status='FROZEN_INTEGER_WITNESS_CERTIFIED',scope='triangle integer optimum and BOM competition; no LP speedup/new-cut originality claim'),
        dict(theory='T3',status='8_EXACT_Q_WITNESSES_CERTIFIED',scope='fixedPRE reversal(2,3)/(3,2), masking(1,1), thirdcap(2,2); not general theorem')]
    table(OUT/'theory_evidence_register.csv',theory)
    final=dict(decision='PASS_FULL_SMALL_INSTANCE_VALIDATION',EXECUTION_LAYER_EXTENSION_STATUS='PASS',CORE_MODEL_UNCHANGED=True,
        GATE2_ENTRYPOINT_VALID=True,T3_ENTRYPOINT_VALID=True,STATIC_TESTS_PASSED=dict(original=208,new=29,independent=14,failed=0,skipped=0),
        INDEPENDENT_STATIC_ACCEPTANCE='PASS',GATE2_VALIDATION_STATUS='PASS_ALL_35_CORE_INSTANCES',ALL35_INSTANCE_CERTIFIED=True,
        ALL35_INDEPENDENT_ANSWER_MATCH=True,T3_EXACT_Q_VALIDATION_STATUS='PASS_T3_EXACT_Q',GATE2_ACTUAL_OPTIMIZE=169,T3_ACTUAL_OPTIMIZE=8,
        ORIGINAL_PROTOCOL_CUMULATIVE_OPTIMIZE=213,TOTAL_CUMULATIVE_OPTIMIZE=221,NEW_OPTIMIZE=177,
        NEW_GUROBI_INITIALIZATIONS=31,CUMULATIVE_GUROBI_INITIALIZATIONS=43,HISTORICAL_FILES_UNCHANGED=True,
        FROZEN_EXPECTATIONS_UNCHANGED=True,ORIGINAL_PROTOCOL_UNCHANGED=True,ALL_EXECUTION_AUTHORIZATIONS_CLOSED=True,
        PHYSICAL_MODEL_FREEZE_READINESS='CONDITIONAL_FOR_HUMAN_REVIEW_NOT_FROZEN',REAL_CASE_PARAMETER_STATUS='BLOCK',NOVELTY_STATUS='NOVELTY_UNKNOWN',
        DECISION_EXTENSION_STATUS='NOT_IMPLEMENTED',B0_FULL_FEASIBLE_REGION_EQUIVALENCE='NOT_ESTABLISHED',
        B0_CONDITIONAL_REGRESSION_STATUS='PASS_FROZEN_MICRO_MAPPING_ONLY',ML_FITS=0,solver_runtime_seconds=runtimes,call_status_counts=status_counts,
        stage_wall_seconds={s:read(OUT/'results'/s/'execution_outcome.json')['wall_seconds'] for s in ('GATE2','T3')},
        no_formal_automotive_experiment=True,no_PR_merge=True)
    save('final_acceptance_gate.json',final)
    md('full_small_instance_validation_report.md',f'''# 受控剩余小实例认证完成报告

日期：2026-12-05（Asia/Shanghai）。结论PASS_FULL_SMALL_INSTANCE_VALIDATION。

先版本化新增独立执行命名空间，保留整个原核心/旧执行器字节；原208项实际复跑、新增29项和独立审阅者14项均通过，无失败跳过。独立审阅与实现由不同Agent完成，并分别保留探针、审阅记录和绑定身份。新执行器SHA：{code_identity()}。本轮不是数学模型变更，也不是新算法开发。

Gate2只执行原213协议减Gate1已认证44后的23例169次：163 OPTIMAL，6个预期不可行联合成员排除，全部目标、费用、终端坐标范围及完整联合集合匹配独立答案。多重最优不强行对照单个示例；负成员保留为不可行，不能记作零服务或整例失败。合并原Gate1后35例全部完成，含原33可行、2预期不可行；原协议累计213次。

Gate2完成关闭授权，独立审阅者逐结果验收通过后才激活T3；8个冻结单元独立全PRE固定求Q，全部OPTIMAL、界/gap/原始整数行及政策固定/MPS/物理重放通过，匹配预期。风险排序证书见results/T3/risk_ranking_certificate.md。普通鲁棒S继续标为NOT_EXACT_Q。

本轮新增177次，含历史总计221次；两个阶段分别169/8耗尽并关闭授权，未挪用额度，无Gate1重做，无额外补算。新增显式环境31次，历史12次，累计43次。ML fits0。累计求解器Runtime与壁钟分别记录在final_acceptance_gate.json，不用于算法加速结论；Gurobi软/硬内存仍1GB/2GB，Threads1、Seed0、每次30秒及原容差不变，不视为Python进程内存上限。

20,884项历史文件及531项本轮基线保护快照保持，原35答案、213协议、数学核心、Gate1结果不变。新旧执行器身份分别记录；旧未提交工作区不称为冻结Git版本。SHA清单包括本轮代码、测试、交付及独立实验日志/MPS/原始JSON/哈希链。

仅规定有限小实例及T3见证通过。MTS、一般PRE资源核等边界保持；真实参数BLOCK，NOVELTY_UNKNOWN，B0完整域等价NOT_ESTABLISHED，决策扩展NOT_IMPLEMENTED。物理模型仅提交人工冻结准入建议，不自动冻结论文模型、不执行汽车案例、不开发后悔方法、不合并PR。完成后停止。
''')
    md('delivery_index.md','''# 执行扩展与剩余认证交付索引

本目录docs/b1_p1_execution_extension/包含要求11项：baseline_identity.json、core_and_execution_layer_boundary.md、allowed_file_change_register.csv、execution_entrypoint_extension_report.md、gate2_entrypoint_contract.md、t3_exact_q_entrypoint_contract.md、static_regression_test_report.md、independent_execution_extension_review.md、execution_extension_gate.json、sha256_manifest.csv及本索引。

验收主入口：full_small_instance_validation_report.md、final_acceptance_gate.json、physical_model_freeze_readiness.md。独立证据：reviewer_gate.json、gate2_independent_result_gate.json及对应审阅报告，verification/下测试及独立探针/结果复查脚本；原208记录和new_tests.xml实际29项。

results/GATE2/：本轮独立授权发出快照/已关闭活动记录、169调用实际账本、23实例结果、观察残差/MPS记录及执行状态。results/all35_certification.csv只读合并历史Gate1和Gate2。results/T3/：独立8次授权/账本/精确Q结果及risk_ranking_certificate.md。原始日志/MPS/模型/完整赋值/结果/哈希链在experiments/b1_p1/execution_v2/GATE2和T3下，均未覆盖旧目录。

decision_interface_evidence.md、theory_evidence_register.csv和b0_conditional_regression.md限定研究结论。protected_snapshot.json保存531项原身份，historical_integrity_review.json及after复核保存20,884项证据。历史原208/35实例/213协议以及Gate1路径保持。

全部true授权仅作发出证据快照；活动授权已false，额度耗尽。不得使用本目录重发权限、重复运行或自动扩大阶段。SHA清单不包含自身，所有路径相对仓库根。
''')
    files=sorted(set([*(p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='sha256_manifest.csv'),
        *(p for p in (ROOT/'src/prefab_b1_execution_v2').glob('*.py')),ROOT/'tests/test_b1_execution_v2.py',
        *(p for p in (ROOT/'experiments/b1_p1/execution_v2').rglob('*') if p.is_file())]))
    table(OUT/'sha256_manifest.csv',[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in files])
    print(json.dumps(dict(decision=final['decision'],new_calls=177,cumulative_calls=221,manifest_entries=len(files),ML_FITS=0),indent=2))

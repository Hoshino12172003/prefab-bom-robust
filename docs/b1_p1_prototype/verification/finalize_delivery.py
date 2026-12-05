"""Seal only this development deliverable after test and historical protection PASS."""
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(Path(__file__).resolve().parent))
from prefab_b1_p1.execution import code_identity
from protect_history import snapshot


def write(name,value):
    (OUT/name).write_text(value.strip()+'\n',encoding='utf-8')


def js(name,value):write(name,json.dumps(value,ensure_ascii=False,indent=2))


def own_files():
    return sorted([p for folder in (OUT,ROOT/'src/prefab_b1_p1') for p in folder.rglob('*')
                   if p.is_file() and '__pycache__' not in p.parts]+[ROOT/'tests/test_b1_p1.py'])


if __name__=='__main__':
    tests=json.loads((OUT/'verification/no_solver_test_summary.json').read_text(encoding='utf-8'))
    history=json.loads((OUT/'history_integrity_after.json').read_text(encoding='utf-8'))
    static=json.loads((OUT/'verification/static_delivery_validation.json').read_text(encoding='utf-8'))
    tasks=json.loads((OUT/'validation_task_manifest.json').read_text(encoding='utf-8'))
    auth=json.loads((OUT/'execution_authorization.json').read_text(encoding='utf-8'))
    assert tests['passed'] and history['passed'] and static['authorization_gate'].startswith('PASS')
    assert tasks['code_sha256']==code_identity() and auth['execution_authorized'] is False
    sizes=list(csv.DictReader((OUT/'small_instance_static_size.csv').open(encoding='utf-8-sig')))
    total=tests['B1_P1_tests']+tests['B0_regression_tests']+tests['B1_R_math_regression_tests']
    write('04_no_solver_verification_report.md',f'''# 无求解器验证报告

本轮最终通过{total}项检查：B1-P1新增{tests['B1_P1_tests']}项、原B0回归{tests['B0_regression_tests']}项、B1-R数学回归{tests['B1_R_math_regression_tests']}项。原B1-R检查通过只读import执行，不覆盖其历史报告。原始pytest XML、完整文本、分项计数见verification/。

测试覆盖schema完整性及未知字段拒绝、有理数与界、物料守恒、联产、零日DAG及显式事件顺序、正提前期、BTO身份、释放floor及边界不重计、自由/锁定共同库容、跨标签物理上界、日共享资源、准备总配额、历史到货及持续占用、期末管道、费用账、合法JIT、非零暴露、非预见性、T1全部列明最优政策、T2整数见证、T3翻转/遮蔽/截断、TIME_LIMIT/INFEASIBLE/错误界/mismatch停止及授权门。

显式负向测试故意违反物理或数学条件，必须被拒绝或使原始矩阵审计失败。手算见证通过矩阵只是可行性/费用核验，不是求解器最优认证；最优答案来自独立解析上界和有限端点枚举。

跨Python HASHSEED=1和17重新构建35个模型的SHA一致；这项检查关闭了开发中发现的无序集合遍历问题。CLI对35份冻结小例重建、整数放大和SHA核验通过，dry-run调用求解器0次；实际execute入口在false授权下PermissionError退出且不创建结果目录。

本进程设置Gurobi导入tripwire，实际SDK导入尝试{len(tests['SDK_import_attempts'])}、模块已加载false、环境初始化0、optimize0、ML fits0。未开展正式实验、未开发新算法。''')
    decision=dict(
        BASELINE_IDENTITY='PASS_HASH_VERIFIED_UNCOMMITTED_WORKTREE_SNAPSHOT',
        B1_R_SMALL_INTERFACE_CLOSURE='PASS_WITH_DECLARED_BTO_FIXED_EVENT_DOMAIN',
        PARAMETRIC_RESEARCH_SPECIFICATION='CONDITIONAL_SCOPE_EXPLICIT',
        PROTOTYPE_IMPLEMENTATION='COMPLETE_WITH_DECLARED_SCOPE_LIMITS',
        NO_SOLVER_VERIFICATION='PASS',
        SYNTHETIC_REFERENCE_READINESS='READY_FOR_INDEPENDENT_REVIEW',
        DIRECT_MILP_EXACT_SOLVER_VALIDATION='NOT_EXECUTED',
        AUTOMOTIVE_SOURCE_COMPILATION='PASS_SOURCE_STRUCTURE_ONLY',
        AUTOMOTIVE_COMPLETE_NUMERIC_INSTANCE='BLOCK_MISSING_PARAMETERS_AND_INTERPRETATIONS',
        B0_COMPLETE_FEASIBLE_SET_EQUIVALENCE='NOT_ESTABLISHED',
        REAL_CASE_ECONOMIC_CALIBRATION='BLOCK',REAL_CASE_OPERATIONAL_CALIBRATION='BLOCK',
        MODEL_ORIGINALITY='NOVELTY_UNKNOWN',ALGORITHM_ORIGINALITY='NO_NEW_ALGORITHM_CLAIM',
        FORMAL_PAPER_EXPERIMENT_READINESS='BLOCK',
        NEXT_STAGE='HUMAN_REVIEW_AND_SEPARATE_SMALL_SOLVER_AUTHORIZATION_REQUIRED',
        SOLVER_EXECUTION_AUTHORIZED=False,Gurobi_initializations=0,optimize_calls=0,ML_fits=0,
        synthetic_instances=len(tasks['tasks']),proposed_optimize_call_budget=tasks['total_call_budget'],
        proposed_Gurobi_environment_initialization_budget=len(tasks['tasks']),
        worst_case_solver_time_seconds=tasks['total_call_budget']*30,no_solver_tests=total,
        protected_historical_files=history['checked'],changed_historical_files=0,
        max_small_model_integer_variables=max(int(s['integer_variables']) for s in sizes),
        max_small_model_constraints=max(int(s['constraints']) for s in sizes),
        max_small_model_nonzeros=max(int(s['nonzeros']) for s in sizes),code_sha256=code_identity())
    js('12_prototype_decision.json',decision)
    js('prototype_decision.json',decision)
    write('12_independent_review_admission.md',f'''# B1-P1人工审阅准入

独立代码、严格BTO/固定事件域schema、有限风险Direct整数矩阵、mock认证门、小例独立参考及完整汽车源结构编译已交付。无求解器测试{total}项通过，35个模型的跨进程身份和精确放大通过；{history['checked']}个历史保护文件哈希不变。

下一阶段候选验证规模：35项，最多213次小例optimize、35次环境初始化；单次30秒，最坏纯求解器时间6390秒（106.5分钟），不含构建、认证、IO。此为申请审核的上限，不是实际调用或性能预测。单worker、内部软1GB硬2GB；不保证Python进程总内存。

尚未关闭：真实SDK/license/精确最优认证；B0全状态与全部可行域等价；真实案例release/计划/准备参数/风险数值；紧库容下固定日内事件口径与任意拆批运营的差异；MTS等未支持域；文献全文及原创性。详见open_issues.csv，不能将不同层级的BLOCK统归为代码不可开发，也不能将代码完成提升为实证校准或原创性通过。

**停留状态：READY_FOR_INDEPENDENT_HUMAN_REVIEW。SOLVER_EXECUTION_AUTHORIZED=false。**

当前仅申请人工审阅本轮规格与35项独立协议；本轮不请求或使用旧pilot授权，不自动执行任何求解、不修改历史结果、不合并PR。''')
    write('13_delivery_index.md','''# B1-P1交付索引

1. 01_implementation_specification.md：六项接口、有限事件模型及支持域。
2. 02_schema_and_field_dictionary.md、instance_schema_fields.csv：schema与单位/来源规则。
3. ../../src/prefab_b1_p1/：Direct模型、校验、风险、源编译、精确核验及硬授权入口。
4. 04_no_solver_verification_report.md、verification/：原始测试、XML和机器报告。
5. synthetic_instances/、hand_calculated_reference_results.csv、witnesses/、small_instance_hypotheses.csv：预先小例、独立答案、完整政策范围及手工轨迹。
6. 06_B0_mapping_and_regression.md、b0_release_mapping_audit.json：B0映射条件及未成立等价的反例。
7. 07_automotive_static_compilation.md、automotive_source_compilation.json：原XLSB重新读取的完整源结构。
8. 08_scale_and_algorithm_boundary.md、small_instance_static_size.csv：实际小模型规模及汽车结构上界。
9. 09_solver_validation_protocol.md、validation_task_manifest.json、protocols/：小例调用预算与预先规则。
10. 03_direct_milp_and_certification.md、10_execution_commands.md：资源、日志、失败及实际入口。
11. execution_authorization.json：默认false。
12. history_before_sha256.csv、history_integrity_after.json、sha256_manifest.csv：历史保护及本轮哈希。
13. git_before.json、git_after.json、worktree_change_classification.json：Git身份与既有/本轮修改区分。

formula_implementation_traceability.csv对应B1R.01–39；risk_parameter_register.csv对应小例实际风险参数；11_literature_gap_status.md及literature_acquisition_leads.csv保留合法渠道与UNKNOWN；open_issues.csv列严重程度；12_prototype_decision.json为本轮分层决定。

本轮所有可执行文件保存在D盘本仓库中。没有创建/合并PR，也没有把历史未提交工作归入本轮提交。SHA清单不包含其自身与Python缓存。''')
    # Place final filenames before the status snapshot, so it lists all new artifacts.
    for name in ('sha256_manifest.csv','delivery_verification.json','worktree_change_classification.json'):
        (OUT/name).touch(exist_ok=True)
    before=json.loads((OUT/'git_before.json').read_text(encoding='utf-8'));after=snapshot()
    js('git_after.json',after)
    def new_line(line):
        path=line[3:]
        return path.startswith(('docs/b1_p1_prototype/','src/prefab_b1_p1/','tests/test_b1_p1.py'))
    oldstatus=before['status_porcelain']
    # The first bootstrap snapshot used strip(), removing the initial blank
    # index-status character. Preserve that original file and normalize only here.
    if oldstatus.startswith('M '):oldstatus=' '+oldstatus
    oldlines=set(filter(None,oldstatus.splitlines()));newlines=set(filter(None,after['status_porcelain'].splitlines()))
    unexpected=(oldlines-newlines)|{line for line in newlines-oldlines if not new_line(line)}
    # Bootstrap files existed when the before Git snapshot was taken; they are
    # explicitly attributed to this task, not mislabeled as historical work.
    oldlines={line for line in oldlines if not new_line(line)}
    assert before['branch']==after['branch'] and before['head']==after['head']
    assert before['tracked_diff']==after['tracked_diff'] and not unexpected,unexpected
    js('worktree_change_classification.json',dict(branch=after['branch'],HEAD=after['head'],
        existing_tracked_modifications=before['tracked_diff'].splitlines(),existing_tracked_bytes_unchanged=True,
        preexisting_status_entries=sorted(oldlines),new_scope=['docs/b1_p1_prototype/','src/prefab_b1_p1/','tests/test_b1_p1.py'],
        before_snapshot_bootstrap_files_are_this_task=True,unexpected_status_changes=sorted(unexpected),
        committed_this_task=False,PR_created=False,PR_merged=False))
    js('delivery_verification.json',dict(status='PASS_STATIC_DEVELOPMENT_DELIVERY',no_solver_tests=total,
        small_models=35,model_identity_and_scaling='PASS',history_protection=history,authorization=False,
        Gurobi_initializations=0,optimize_calls=0,ML_fits=0,branch=after['branch'],HEAD=after['head'],
        committed_snapshot=False,code_sha256=code_identity()))
    files=[p for p in own_files() if p!=OUT/'sha256_manifest.csv']
    with (OUT/'sha256_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['path','sha256','bytes'])
        for p in files:w.writerow([p.relative_to(ROOT).as_posix(),hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size])
    for row in csv.DictReader((OUT/'sha256_manifest.csv').open(encoding='utf-8-sig')):
        assert hashlib.sha256((ROOT/row['path']).read_bytes()).hexdigest()==row['sha256']
    print(json.dumps(dict(delivery_files=len(files),status='PASS',tests=total,protected=history['checked'],
                         actual_optimize_calls=0,execution_authorized=False,
                         manifest_sha256=hashlib.sha256((OUT/'sha256_manifest.csv').read_bytes()).hexdigest()),indent=2))

"""Generate the scoped Gate 1 reports and a complete read-only result manifest."""
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
R1=ROOT/'docs/b1_p1_targeted_remediation'
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
from prefab_b1_p1.execution import code_identity


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def md(name,value):(OUT/name).write_text(value.strip()+'\n',encoding='utf-8')
def rows(name):
    with (OUT/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def table(name,items):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)


if __name__=='__main__':
    assert 'gurobipy' not in sys.modules
    review=read(OUT/'targeted_review_gate.json');stats=read(OUT/'execution_statistics.json')
    archive=read(OUT/'result_archive_audit.json');auth=read(OUT/'gate1_authorization_record.json')
    issued=read(OUT/'authorization_issued.json');observation=read(OUT/'execution_observation.json')
    run=Path(issued['run_directory']);instances=rows('gate1_instance_results.csv');calls=rows('gate1_actual_call_ledger.csv')
    assert review['all_conditions_passed'] and archive['passed'] and stats['actual_optimize_calls']==44
    assert auth['execution_authorized'] is False and observation['status']=='GATE_COMPLETE'
    assert read(OUT/'historical_sha_after.json')['passed'] and stats['certified_instances']==12
    assert stats['all_material_balance_residuals_zero'] and stats['all_constraint_residuals_zero']
    assert code_identity()==review['code_sha256']
    md('gate1_information_structure_audit.md',r'''
# Gate 1信息结构与固定政策审计

结论：声明的两阶段、BTO、有限事件域内通过本轮覆盖的数值检查；未覆盖的固定完整政策/Q接口保持待验证。

PRE的$q,J,X$在完整展开模型中只有一份，不带风险索引。POST的$q,F,K,y$各情景独立；风险揭示时整个风险轨迹已知，这是两阶段完全轨迹揭示假设，不是逐日逐步揭示的多阶段模型。44份实际MPS与此结构逐系数核对一致，没有用不同情景的独立PRE列替代共享准备政策。

T1_base的实际二级最优见证采购通用组件2、提前转换A1，揭示库存(C,A,B)=(1,1,0)。R1使用已形成A履约；R2将共享C经postB转换用于B履约。相同PRE政策、情景相关用途分配的完整赋值见information_structure_witness.json及原结果witness。两场景实际服务均1，只标为ACHIEVED_NOT_EXACT_Q；不得由此认定精确Q并列或完成T3排序认证。

BTO_release的1辆服务依照冻结释放/装配资格；独立事件重放对全部42个可行调用恢复每个J/F/X/K状态，和实际赋值一致。locked_release按累计floor在期初一次计入、随后只计释放增量，没有重复释放；共同库容仍计自由和锁定份额。正常/保护物料来源、历史到货和专用准备资源边界保持原实例口径，并非验证企业真实剩余能力。

## 固定接口覆盖边界

本Gate 1的12份输入都没有fixed_terminal字段。该公共参数路径由本轮静态回归证明；不能说已经通过本轮参数化固定政策的真实数值认证。

Gate 1真实成员检查的临时X等式已经由MPS及见证核验，目标层锁定也正确。但成员检查允许重新选择其他PRE数量/时序，只是在认证服务/费用集合内固定终端投影。它不等于固定全部PRE政策。固定全PRE、单情景独立最大化、精确Q的额外8次仍未授权、未执行。

没有在求解后改动实例/答案以使信息结构成立。两阶段非预见性在声明域内PASS；完整逐情景Q评价数值覆盖PENDING。没有实现后悔决策。
''')
    md('gate1_objective_semantics_audit.md',r'''
# Gate 1目标、认证与最优集合语义

## 真实目标层

第一层最大化$eta$，满足$etale S_omega$；第二层在已认证最优$eta^*$的等式下，最小化同一流量增量台账的准备费用。没有epsilon加权，没有按结果调整成本/预算。每层只接受冻结状态和值，完整整数解按原始有理系数行检查、gap=0且目标/界匹配后才进入下一层。

实际MPS逐项核验44次的目标方向/系数、原约束、整数界、服务锁定、费用锁定和政策成员等式。42次OPTIMAL目标与界闭合，全部独立答案吻合；2次按预期INFEASIBLE，与独立有限枚举一致，服务/费用均NULL，绝非零服务。

## 最优库存集合

原协议通过固定两层最优值后的每坐标min/max及联合成员，认证终端库存投影，不能把坐标包络当成可行笛卡尔积。实际结果与独立枚举的联合集合及坐标界一致。10个可行实例本轮终端投影都只有1个成员（包括没有保护资格坐标时的空投影{}）；这是这些小例的结果，不能据此认定所有准备轨迹唯一。Gate 2的多重最优专项未执行，不由本轮概括。

## 禁止误读为精确Q

$Q(x,omega)=max_{y_omegain Y(x,omega)}S(x,y_omega)$必须固定完整第一阶段并独立最大化该场景服务。本轮鲁棒解的scenario_services均带ROBUST_SOLUTION_ACHIEVED_SERVICE_NOT_EXACT_Q标记。即使单情景或两场景实际值恰与解析Q相同，也没有执行对应的独立固定PRE Q证书任务。T3额外8次保持PENDING，不从S或eta反推其数值认证通过。

## 不可行与正常计划

hard_storage_infeasible按硬库容构造不可行；plan_FIXED的正常计划等式与中断后能力冲突，仍不可行；plan_UPPER保持同一预设上界解释，服务0、费用0。没有为求可行切换计划模式，没有将不可行记录为服务0，也未静默丢弃这两个负例。

本轮认证依赖精确行残差、MPS身份、独立事件重放、手算/独立穷尽目标和终端投影，不仅是OPTIMAL状态。它不是一般参数理论证明或正式模型冻结。
''')
    theory=[
        dict(theory='T1',mechanism='共享组件与专用总成的联合准备',Gate1_instances='T1_base',
            observed_evidence='service=1; cost=4; terminal C=1,A=1,B=0; full terminal range/member matches independent enumeration',
            status='PARTIAL_NUMERICAL_EVIDENCE',not_certified='general thresholds/resource intervals/star extensions/novelty'),
        dict(theory='T2',mechanism='BOM多投入多产出、齐套与共享资源竞争',Gate1_instances='multilevel;shared_component;multi_input_output',
            observed_evidence='services1,1,2; original rows and independent replay agree; no duplicated shared input',
            status='BASIC_FLOW_RESOURCE_NUMERICAL_EVIDENCE',not_certified='T2 integer inequality strength/LP improvement/new algorithm'),
        dict(theory='T3',mechanism='风险遮蔽、第三物料截断与严格排序翻转',Gate1_instances='NONE_OF_THE_FOUR_T3_EXACT_Q_WITNESSES',
            observed_evidence='T1_base adaptive recourse is not independently certified Q or a strict reversal',
            status='PENDING',not_certified='all8 supplemental fixed-full-PRE Q queries remain unauthorized and unexecuted')]
    table('gate1_theory_evidence_register.csv',theory)
    md('decision_extension_interface_status.md','''
# 后续决策方法接口数值证据

|接口|静态|本Gate 1数值覆盖|仍需什么|
|---|---|---|---|
|固定第一阶段政策|完整PRE快照及等式、fixed_terminal回归PASS|终端成员X等式PASS；没有fixed_terminal输入或完整PRE固定评价|后续独立授权验证，不扩大本次44次|
|共享组件情景相关分配|PASS|T1_base同一PRE，R1/R2不同追索用途PASS|不外推至原汽车案例不存在的底层共享结构|
|单情景独立优化|静态规格PASS|NR全展开小例已求；独立固定政策单情景Q入口未执行|8次补充另行复审及授权|
|精确Q评价|语义/拒绝路径mock通过|PENDING，无真实固定完整PRE Q标签|8次补充未授权|
|准备方案可追踪|PASS|PRE q/J/X、逐事件重放、MPS、日志、来源SHA均PASS|真实企业数值校准仍BLOCK|
|服务与经济目标独立记录|PASS|两层记录、服务锁定、费用锁定和投影验证PASS|不代表后悔目标已建成或有原创性|

没有开发后悔决策、服务保障下最小最大后悔、Benders/C&CG、GNN或ML。接口兼容性不是决策方法完成。T1/T2/T3完整理论及创新状态不因Gate 1通过而升级。真实案例参数BLOCK、B0完整域等价NOT_ESTABLISHED、NOVELTY_UNKNOWN保留。
''')
    gate=dict(decision='PASS_GATE_1',TARGETED_INDEPENDENT_REVIEW='PASS',BASELINE_IDENTITY_VERIFIED=True,
        GATE1_EXECUTION_AUTHORIZED=False,GATE1_EXECUTION_WAS_CONDITIONALLY_AUTHORIZED=True,
        AUTHORIZATION_FINAL_STATE='CLOSED_AND44_SLOTS_EXHAUSTED',GATE1_INSTANCE_PLANNED=12,
        GATE1_INSTANCE_COMPLETED=12,GATE1_INSTANCE_CERTIFIED=12,GATE1_FEASIBLE_LEXICOGRAPHIC_CERTIFIED=10,
        GATE1_EXPECTED_INFEASIBLE_CERTIFIED=2,GATE1_OPTIMIZE_LIMIT=44,GATE1_ACTUAL_OPTIMIZE_CALLS=44,
        INDEPENDENT_ANSWER_MATCH=True,PHYSICAL_FEASIBILITY_VALID='PASS_FOR_FEASIBLE_SOLUTIONS; EXPECTED_INFEASIBILITY_CORRECTLY_RETAINED',
        INFORMATION_STRUCTURE_VALID='PASS_WITHIN_FROZEN_BTO_TWO_STAGE_DOMAIN',
        FIXED_POLICY_VALID='STATIC_PASS; TERMINAL_MEMBERSHIP_NUMERICAL_PASS; FULL_PRE_Q_NOT_NUMERICALLY_COVERED',
        OBJECTIVE_SEMANTICS_VALID=True,EXACT_Q_VALIDATION_STATUS='PENDING_SEPARATE8_UNAUTHORIZED',
        T1_EVIDENCE_STATUS='PARTIAL_NUMERICAL_EVIDENCE',T2_EVIDENCE_STATUS='BASIC_FLOW_RESOURCE_NUMERICAL_EVIDENCE',
        T3_EVIDENCE_STATUS='PENDING',HISTORICAL_FILES_UNCHANGED=True,ORIGINAL_PROTOCOL_UNCHANGED=True,
        FROZEN_EXPECTATIONS_UNCHANGED=True,B0_FULL_FEASIBLE_REGION_EQUIVALENCE='NOT_ESTABLISHED',
        REAL_CASE_PARAMETER_STATUS='BLOCK',NOVELTY_STATUS='NOVELTY_UNKNOWN',ML_FITS=0,
        GUROBI_INITIALIZATIONS=12,solver_version='13.0.1',STATIC_TESTS_PASSED=208,STATIC_TESTS_FAILED=0,STATIC_TESTS_SKIPPED=0,
        T3_SUPPLEMENTAL_ACTUAL_OPTIMIZE_CALLS=0,GATE2_ACTUAL_OPTIMIZE_CALLS=0,AUTOMOTIVE_ACTUAL_OPTIMIZE_CALLS=0,
        code_sha256=code_identity(),protocol_sha256=sha(R1/'gate1_protocol.json'),
        full35_numerical_certification=False,B1R_formally_frozen=False,formal_experiments_authorized=False,
        result_scope='12 frozen synthetic core instances only; 2 expected infeasible instances count as certified negative controls',
        next_action='STOP_FOR_INDEPENDENT_RESULT_REVIEW_NO_AUTOMATIC_NEXT_STAGE')
    save('gate1_acceptance_gate.json',gate)
    overview='\n'.join('|'+ '|'.join(str(r[k]) if r[k] else 'NULL' for k in ('instance_id','status','service','cost','calls'))+'|' for r in instances)
    baseline=read(OUT/'static_review.json')
    md('gate1_validation_report.md',f'''
# B1-P1 Gate 1有限数值认证报告

日期：2026-12-04（Asia/Shanghai）。最终结论：**PASS_GATE_1**。

仅代表冻结12个合成核心实例在本协议范围内通过；10例可行词典序最优，2例预先设计为不可行的负例正确判为不可行。不是12个可行最优，不是完整35例、精确Q专项、真实汽车案例或理论原创性认证。

## 授权与身份

先完成针对性独立复审：208项检查通过、失败0、跳过0；35例独立有限枚举重跑一致；原193清单及整改71项SHA复核；原213行中Gate 1的44个目标、锁定、输入和预期逐一比对。20,884项历史保护SHA在执行前后均全部匹配。原193活动源码中此前授权修改的5项通过原字节备份核对，不谎称193项原位均未改。

分支`{baseline['branch']}`，HEAD `{baseline['HEAD']}`；既有未提交成果保留，完整工作区开始/结束见workspace_before.txt、workspace_after.txt。数学规格仍B1R.01–39；实现修订B1-P1-R1、schema B1-P1-0.1；代码SHA `{code_identity()}`，协议SHA `{gate['protocol_sha256']}`。本轮没有修改模型/原型代码、实例、答案、风险或冻结协议。

用户条件性授权仅在复审通过后发出，绑定代码、协议、每实例配置、任务清单、44上限及运行路径。原false授权文件未改；本轮独立活动记录gate1_authorization_record.json执行结束已false，issued快照及closure记录保留。现有控制器完成44个有序槽，余量0，重复/其他阶段无可用额度。没有自动Gate 2或补算。

## 实际执行

Gurobi13.0.1，12次显式环境启动，真实optimize44次（日志块、MPS与哈希账本三重计数一致）：42次OPTIMAL、2次预期INFEASIBLE；超时/未认证/失败0，无重试。单worker、Threads1、Seed0、单次30秒、SoftMemLimit1GB/MemLimit2GB、gap0和原数值容差保持。没有套用旧Oracle pilot的180秒或3/4GB限制。

累计solver Runtime约{stats['solver_runtime_seconds']:.6f}秒；本轮执行壁钟约{stats['wall_seconds']:.6f}秒。两个口径不同，不能将差值全部归因于某一环节，更不能据此宣称算法加速。观察到最大Gurobi环境内存{stats['max_solver_environment_memory_GB']:.9f}GB；Python进程峰值未测，环境内存限制不等于整个进程的绝对内存保证。

|实例|认证状态|最坏服务|标准化准备费用|调用数|
|---|---|---:|---:|---:|
{overview}

服务和费用为冻结合成实例的单位/标准化台账口径，不是企业经济校准。上述NULL不可行值没有改成0。

## 数值与物理交叉认证

全部42个可行调用gap=0、objective与bound匹配独立预期；原始行最大违反量和物料平衡残差均0，整数残差0，独立事件重放恢复全部库存/释放状态与实际赋值一致。2个不可行记录无可行见证，残差保持NULL；Gurobi不可行判定与独立穷尽相符，未伪造不可行的原始矩阵解证书。

另用不导入SDK的独立MPS读取器检查全部44份真实逐调用MPS：变量/整数域/上下界、所有原约束、额外服务/费用/成员固定式、目标方向和系数均与冻结模型一致。不是仅凭OPTIMAL或程序能运行判通过。每调用记录见gate1_actual_call_ledger.csv；物理残差见gate1_physical_residual_audit.csv；独立答案见gate1_independent_answer_comparison.csv。

12份原始solver.log、12份基础MPS、44份逐调用MPS、原始调用JSON、层结果、模型/执行身份、结果及各任务原归档SHA全部保留。日志暂存文件在关闭后由原执行器复制、SHA验证再删除，原暂存目录均不存在。

## 科研解释和未认证范围

T1_base验证给定共享/专用准备实例的服务1、费用4、库存(C,A,B)=(1,1,0)，以及相同PRE在不同风险下的不同追索用途。T2只验证本轮齐套/共享资源基本流账；不认证整数强化改善。T3遮蔽/截断/翻转的精确Q专项仍PENDING，额外8次未授权、未执行。

全部scenario_services明确为鲁棒解已实现服务，未称为exact Q。12个输入均无fixed_terminal；公共固定参数由静态回归支持，真实成员检查只认证终端X等式，不能冒充固定所有PRE q/J/X的独立Q评价。最优集合只认证终端投影，本轮10可行例投影各1成员，不宣称准备时序唯一。详见信息结构、目标语义及接口状态报告。

B0完整可行域等价仍NOT_ESTABLISHED；真实案例数值参数BLOCK；NOVELTY_UNKNOWN；B1-R未正式冻结。ML fits0，Gate 2/T3专项/汽车优化0，没有训练或开发后悔模型/新分解算法，没有合并PR。

## 最终停止

Gate 1已完成、44槽耗尽、本轮有限授权已关闭。结果待独立人工验收，不进入下一阶段。完整最终字段在gate1_acceptance_gate.json。只读报告脚本曾出现重复字典键导致CSV组装错误，已在本轮报告脚本内修正并记录；不涉及模型/求解器/控制器，不重算任何查询，原始结果未改。
''')
    md('delivery_index.md','''
# Gate 1交付索引

根目录：docs/b1_p1_gate1_validation/。优先阅读gate1_validation_report.md和gate1_acceptance_gate.json。

|编号|交付|
|---|---|
|1|targeted_independent_review.md|
|2|gate1_authorization_record.json（当前false；授权原件快照authorization_issued.json，关闭记录authorization_closure.json）|
|3|gate1_execution_manifest.csv（忠实保留冻结清单，其execution_authorized=false是原计划元数据；实际授权另见2）|
|4|gate1_actual_call_ledger.csv（真实44次，包含模型/参数/界/gap/规模/残差/认证/独立答案）|
|5|gate1_instance_results.csv|
|6|gate1_independent_answer_comparison.csv|
|7|gate1_physical_residual_audit.csv|
|8|gate1_information_structure_audit.md|
|9|gate1_objective_semantics_audit.md|
|10|gate1_theory_evidence_register.csv|
|11|decision_extension_interface_status.md|
|12|gate1_validation_report.md|
|13|gate1_acceptance_gate.json|
|14|sha256_manifest.csv（本目录全部交付和本次实验档案；不含自身）|
|15|delivery_index.md|

实验目录：experiments/b1_p1/gate1_runs/B1-P1-R1-GATE1-001/。ledger.jsonl为哈希链原账本；calls/为每调用原始结果；tasks/各实例有原日志、基础/逐调用MPS、逐层记录、模型规格、身份、结果、原归档清单及completion标志。没有覆盖旧实验。

附证据：targeted_review_gate.json、static_review.json、historical_sha_review.json、historical_sha_after.json、independent35_recheck.json、independent_runtime_audit.json、information_structure_witness.json、result_archive_audit.json、execution_statistics.json、execution_observation.json、workspace_before.txt/after.txt。verification/保存本轮只读复核/报告/委托原入口脚本及208项完整测试输出。

复核脚本与读取器不初始化Gurobi；prepare_authorization.py已运行一次不得重发，execute_and_observe.py因授权false及已有目录不能重跑。本轮授权关闭，不提供自动再授权或补算。需保留UNKNOWN/PENDING/BLOCK及NOVELTY_UNKNOWN，不因Gate 1通过升级模型冻结或创新性状态。
''')
    files=sorted([p for base in (OUT,run) for p in base.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p!=OUT/'sha256_manifest.csv'])
    with (OUT/'sha256_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['path','sha256','bytes']);w.writeheader()
        w.writerows(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in files)
    print(json.dumps(dict(decision=gate['decision'],instances=12,calls=44,history_unchanged=True,
        SHA_entries=len(files),execution_authorized=False,T3='PENDING',ML_FITS=0),indent=2))

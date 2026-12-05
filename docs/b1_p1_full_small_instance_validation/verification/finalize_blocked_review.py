"""Document completed acceptance and the existing execution blocker, not fabricated results."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
G1=ROOT/'docs/b1_p1_gate1_validation';R1=ROOT/'docs/b1_p1_targeted_remediation'
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
from prefab_b1_p1.execution import code_identity


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,v):(OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def md(n,text):(OUT/n).write_text(text.strip()+'\n',encoding='utf-8')
def table(n,items):
    with (OUT/n).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
def location(path,needle):
    lines=(ROOT/path).read_text(encoding='utf-8').splitlines()
    return f"`{path}:{next(i for i,s in enumerate(lines,1) if needle in s)}`"


if __name__=='__main__':
    result=read(OUT/'gate1_result_recheck.json');history=read(OUT/'historical_integrity_review.json')
    baseline=read(OUT/'baseline_identity.json');block=read(OUT/'execution_entrypoint_blocker.json')
    assert result['passed'] and history['passed'] and history['files']==20884 and 'gurobipy' not in sys.modules
    assert result['code_sha256']==code_identity() and not block['new_authorization_issued']
    assert read(G1/'gate1_authorization_record.json')['execution_authorized'] is False
    gateentry=location('src/prefab_b1_p1/gate1.py',"if p['stage']!='GATE_1'")
    ledgerentry=location('src/prefab_b1_p1/ledger.py',"if p['stage']!='GATE_1'")
    sdkentry=location('src/prefab_b1_p1/execution.py','if not isinstance(controller,Gate1Controller):')
    quotient=location('src/prefab_b1_p1/ledger.py','if index>=44:')
    qentry=location('src/prefab_b1_p1/exact_q.py','def evaluate_with_session')
    qprotocol=location('docs/b1_p1_targeted_remediation/t3_exact_q_supplemental_protocol.json','"live_entry_not_enabled": true')
    md('gate1_independent_result_acceptance.md',f'''
# 阶段A：Gate 1独立结果验收

结论：**PASS_GATE1_INDEPENDENT_ACCEPTANCE**。本阶段新增Gurobi初始化0、optimize0、ML fits0；没有重新求解Gate 1。

## 独立读取和核对

原Gate 1交付/结果254项SHA和最小整改71项SHA逐项匹配。原193清单保留，5项此前整改的源文件由保留原字节副本核验，其余原位核验；本轮没有修改这些文件。35个冻结模型指纹和预期答案复核，独立事件穷尽35例再次计算，与旧独立答案一致。20,884项历史保护文件重新逐文件计算SHA，全匹配。

208项既有无求解器检查的原始证据已核验：pytest XML有178个唯一节点（B1 86、B0 54、整改38），无失败/错误/跳过；完整日志另有30项B1-R unittest的Ran30/OK，合计208。本轮只核验这些真实记录，没有重跑208项，不能将其记为本轮新增208个测试。代码和测试原件SHA相同。

从原始ledger.jsonl重新验证哈希链、调用结果SHA和任务归档，再核对日志44个optimize块及原44行清单。没有使用摘要PASS替代原始证据。42个OPTIMAL调用均核对零gap、目标与界、独立目标、原始整数行；以真实q/y重新事件重放恢复J/F/X/K。物料残差0，原约束精确检查无违反。44份真实MPS逐系数检查原行、目标方向、额外目标锁定及成员政策等式、整数域和界。10个可行实例服务/费用、坐标界和联合终端集合全部匹配独立答案。

hard_storage_infeasible及plan_FIXED两例为预先确定的不可行负例：INFEASIBLE、无解，服务和费用NULL；与独立枚举一致，验收通过，不计为失败或零服务。

## 信息和服务值边界

PRE只有一份共享决策，POST按情景展开；实际T1_base见证保持相同准备方案并按风险改变用途。实际成员检查固定终端X，真实MPS中等式正确；12份输入没有fixed_terminal参数，完整PRE固定接口和独立Q不在Gate 1真实调用覆盖内，保持原范围说明。

最坏服务、次级费用、联合终端投影已认证；scenario_services统一标记ROBUST_SOLUTION_ACHIEVED_SERVICE_NOT_EXACT_Q。没有将非最坏场景实现值认定为独立Q。独立Q数值认证仍PENDING。Gate 1不声称准备时间轨迹唯一，也不概括一般多重最优政策性质。

Gate 1活动授权为false，发出快照/关闭记录/哈希链一致，44槽耗尽，无未决预留。不存在Gate 2或T3新求解记录。本轮只读复核的逐调用摘要在gate1_rechecked_calls.csv；细节见gate1_result_recheck.json。

## 身份

分支`{baseline['branch']}`；HEAD `{baseline['HEAD']}`。数学B1R.01–39，schema B1-P1-0.1，代码修订B1-P1-R1；代码SHA `{baseline['code_sha256']}`。工作区仍包含未提交历史成果，不称为Git正式冻结版本；当前状态见workspace_status.txt。

Gate 1验收通过不自动证明下一阶段已有可用执行器；阶段B的执行准入缺口另见execution_entrypoint_gap.md。
''')
    md('execution_entrypoint_gap.md',f'''
# Gate 2/T3冻结执行入口缺口

严重程度：EXECUTION_BLOCKER。阶段A通过，阶段B在实求解前BLOCK，阶段C尚不具备进入条件。

## 真实代码证据

1. {gateentry}：verify_protocol要求stage=GATE_1、12任务、44调用，其他阶段直接拒绝。
2. {ledgerentry}：Gate1Controller同样硬限定GATE_1/12/44；其授权校验也固定44，{quotient}硬限制全局44次。
3. {sdkentry}：唯一真实SDK入口要求真实Gate1Controller且validate_live_entry通过；不能把任意新会话、假控制器或裸SDK调用作为正式授权执行。
4. 旧CLI.execute不传控制器，不能作为绕过此门的Gate 2入口。旧35例manifest代码身份属于原版，不能替换成新代码而不重新审查。
5. {qentry}提供可注入session的静态单情景评价契约，不含真实SDK授权/执行器；{qprotocol}明确live_entry_not_enabled=true。现有Gate1 execute_authorized按鲁棒两层及其预期字段执行，不是单目标Q的可直接复用实执行接口。

临时目录中用从原清单派生的23任务/169调用描述符检查现有控制器，得到实际拒绝：`{block['existing_controller_rejection']}`。拒绝发生在读取授权和创建运行目录之前。未创建true授权、未导入SDK、未修改冻结协议。证明材料见execution_entrypoint_blocker.json和本轮只读复核脚本。

## 清单关系正确

独立以原call_id扣除Gate 1已执行44行，得到原顺序的剩余169行、23实例，冻结字段planned_gate实际为GATE_2_CORE。44+169=213，原清单没有算术或任务身份冲突。gate2_execution_manifest.csv完整保留原字段/调用ID，并注明NOT_EXECUTED；这只是剩余任务清单，不是新增完成记录。

## 为什么本轮停止

附件第十一节明确禁止“修改冻结代码”，第四节要求“不得绕过任何授权控制”。本指令的条件性求解许可已被识别，但现有控制层无法表达23/169和独立8次Q阶段。改常量、冒名Gate 1、重发耗尽授权、继承后覆盖限制、monkey-patch或直接构造SDK session都会改变/绕过当前控制范围，不能视为合法执行。

因此不签发可运行的Gate 2授权，不调用任何优化；阶段B标BLOCK_GATE2，阶段C不启动。本轮不把单纯权限状态切到true当作执行器已经支持目标阶段的证明。

## 最小后续工作范围（本轮未实施）

需要单独允许执行控制层版本化扩展，并在求解前独立无求解器验收：

- 从现有213逐调用清单建立23/169专属控制器、独立授权、持久账本及相同停止/归档规则，保留Gate 1和旧代码身份。
- 为既有全PRE固定单情景Q规格增加独立8次真实SDK适配及授权门；严格区分其单目标与原鲁棒两层目标。
- 验证新代码身份、旧结果保护、预算隔离、失败计数、拒绝越权、恢复和日志归档；通过后再执行用户相应阶段许可。

不需要为解决此入口缺口改物理数学模型、BOM、35答案、风险、原213任务或Q预期。当前不实施该扩展，不新增研究机制，不伪造Gate 2/T3执行结果。
''')
    save('gate2_authorization_record.json',dict(execution_authorized=False,authorization_issued=False,
        stage='GATE_2_CORE',status='NOT_ACTIVATED_FROZEN_EXECUTOR_UNSUPPORTED',
        user_conditional_permission_received=True,Gate1_independent_acceptance_passed=True,
        max_new_optimize_calls=169,planned_instances=23,actual_optimize_calls=0,
        code_sha256=baseline['code_sha256'],original_call_manifest_sha256=baseline['original213_sha256'],
        remaining_task_manifest_sha256=sha(OUT/'gate2_execution_manifest.csv'),
        executable_stage_protocol_sha256=None,reason='No existing authorized execution entry accepts Gate2 without changing/bypassing frozen code',
        Gate1_authorization_reopened=False,permission_transferred_to_T3=False))
    evidence=[dict(theory='T1',status='GATE1_LIMITED_NUMERICAL_EVIDENCE_REACCEPTED',
        completed_scope='T1_base service1/cost4/terminalC1A1B0; shared PRE and scenario-adaptive use',
        not_completed='remaining T1 resource/star/multiple-optimum numerical cases; general theory and novelty'),
        dict(theory='T2',status='GATE1_BASIC_BOM_FLOW_EVIDENCE_REACCEPTED',
        completed_scope='multilevel/shared_component/multi_input_output original Gate1 results',
        not_completed='Gate2 integer-strengthening witness and any computational improvement claim'),
        dict(theory='T3',status='PENDING_NO_SUPPLEMENTAL_EXECUTION',
        completed_scope='static exact-Q contract and frozen expected values preserved only',
        not_completed='full PRE fixed8 exactQ numerical certificates and risk-ranking certificate')]
    table('theory_evidence_register.csv',evidence)
    md('decision_extension_interface_status.md','''
# 决策研究接口状态（截至阶段B执行前阻塞）

共享组件情景相关分配、服务/费用独立记录及准备轨迹可追踪：Gate 1范围数值证据独立复验通过。终端成员等式在实际MPS中成立，固定全PRE和单情景精确Q接口仍只有静态/模拟证据，8次补充未执行。

专用总成的冻结资格仍在模型及Gate 1 T1_base中有局部见证，不据此声称全部形态/风险组合已认证。完全信息单情景最优基准不是固定政策Q的同一问题，不能从当前结果直接取得；如后续需要，另列合法目标及授权。

Gate 2/T3真实入口需独立版本化扩展验收。没有开发后悔决策，没有从接口兼容性推断方法创新或优势。真实案例参数BLOCK和NOVELTY_UNKNOWN保留。
''')
    md('b0_regression_status.md','''
# B0回归状态

B0_FULL_FEASIBLE_REGION_EQUIVALENCE：NOT_ESTABLISHED。

B0_CONDITIONAL_REGRESSION_STATUS：PENDING_GATE2_NUMERICAL_VALIDATION。

本轮只读重算的35例独立事件枚举仍匹配旧参照；这不是B0/B1双方的完整可行域等价证明。B0相关原协议任务位于尚未执行的Gate 2范围，不能宣称已经取得其Direct MILP认证。Gate 1历史结果保持原样。本轮没有强行修改B1使其匹配B0，没有改变B0、U0或历史实验。
''')
    md('physical_model_freeze_readiness.md','''
# 物理模型冻结准入建议

当前准入：BLOCK，继续人工审查。

已完成：Gate 1的12例/44次原数值结果独立复验通过，含2例正确的预期不可行负例；原代码、数据、协议及历史结果保持。

未完成：Gate 2剩余23例169次、全部35例数值汇总、T3独立精确Q8次、后续独立结果验收。当前冻结执行器仅支持Gate 1，无法在本轮不改代码且不绕过授权的约束下启动下一阶段。

应先处理执行控制层缺口并另行无求解器验收。该建议不要求修改物理模型或答案，也不追加科学机制。此后即使35例及T3专项通过，也只能建议规定小实例范围的物理实现准入；真实汽车案例参数、一般理论证明、原创性及正式论文模型冻结仍需独立决定。
''')
    gate=dict(decision='BLOCK',GATE1_INDEPENDENT_ACCEPTANCE='PASS_GATE1_INDEPENDENT_ACCEPTANCE',
        GATE2_VALIDATION_STATUS='BLOCK_GATE2_BEFORE_EXECUTION_FROZEN_ENTRYPOINT_UNSUPPORTED',
        ALL35_INSTANCE_CERTIFIED=False,CERTIFIED_INSTANCE_COUNT=12,ALL35_INDEPENDENT_ANSWER_MATCH='NUMERICALLY_NOT_COMPLETED; STATIC_ENUMERATION35_MATCH',
        GATE2_ACTUAL_OPTIMIZE_CALLS=0,ORIGINAL_PROTOCOL_CUMULATIVE_OPTIMIZE=44,T3_SUPPLEMENTAL_ACTUAL_OPTIMIZE=0,
        TOTAL_CUMULATIVE_OPTIMIZE=44,NEW_OPTIMIZE_CALLS=0,NEW_GUROBI_INITIALIZATIONS=0,PRIOR_GUROBI_INITIALIZATIONS=12,
        PHYSICAL_FEASIBILITY_VALID='PASS_GATE1_SCOPE; REST_PENDING',INFORMATION_STRUCTURE_VALID='PASS_GATE1_DECLARED_SCOPE; REST_PENDING',
        FIXED_POLICY_VALID='STATIC_AND_GATE1_TERMINAL_MEMBERSHIP_PASS; FULL_PRE_Q_NUMERIC_PENDING',
        OBJECTIVE_SEMANTICS_VALID='PASS_GATE1_SCOPE',EXACT_Q_VALIDATION_STATUS='PENDING_NOT_EXECUTED',
        T1_EVIDENCE_STATUS=evidence[0]['status'],T2_EVIDENCE_STATUS=evidence[1]['status'],T3_EVIDENCE_STATUS='PENDING',
        B0_FULL_FEASIBLE_REGION_EQUIVALENCE='NOT_ESTABLISHED',B0_CONDITIONAL_REGRESSION_STATUS='PENDING_GATE2_NUMERICAL_VALIDATION',
        DECISION_EXTENSION_INTERFACE_STATUS='PARTIAL_GATE1_EVIDENCE; FULL_PRE_EXACT_Q_PENDING',
        REAL_CASE_PARAMETER_STATUS='BLOCK',NOVELTY_STATUS='NOVELTY_UNKNOWN',HISTORICAL_FILES_UNCHANGED=True,
        FROZEN_CODE_UNCHANGED=True,FROZEN_EXPECTATIONS_UNCHANGED=True,ORIGINAL_PROTOCOL_UNCHANGED=True,
        ALL_EXECUTION_AUTHORIZATIONS_CLOSED=True,authorization_scope='B1 Gate1 closed; Gate2/T3 not activated; user conditional permission not consumed',
        ML_FITS=0,remaining_original_instances=23,remaining_original_calls=169,
        blocker='Existing real execution gateway accepts Gate1Controller with12/44 only; no stage-specific Gate2/T3 live gateway',
        required_next_permission='Separate execution-control extension and independent preflight; no core model or frozen input changes',
        core_model_modified=False,new_true_authorization_records=0,B1R_formally_frozen=False)
    save('final_acceptance_gate.json',gate)
    md('full_small_instance_validation_report.md',f'''
# 完整小实例认证任务阶段报告

最终综合结论：**BLOCK**。阶段A：PASS_GATE1_INDEPENDENT_ACCEPTANCE；阶段B在求解前因冻结执行入口不支持而阻塞；阶段C未进入。

## 已完成

Gate 1原始44调用的日志/账本/MPS/结果/独立答案重新核对：42次OPTIMAL、2次预期INFEASIBLE，10例可行词典序最优+2例正确不可行，共12例验收通过。两层目标、目标固定、终端联合集合和物理事件重放一致；不可行保留NULL。208项真实无求解器测试证据经原XML/日志及SHA核验，无失败/跳过；本轮没有重跑208项，不伪造新增测试数量。独立事件枚举35例本轮再次计算一致，不等于其35例MILP都已数值认证。

20,884历史文件全量SHA重新匹配；原193清单、最小整改71项及Gate 1交付/档案254项均通过哈希复核。冻结代码、35答案、原213协议、原风险、历史结果未改。代码身份`{baseline['code_sha256']}`，分支`{baseline['branch']}`、HEAD `{baseline['HEAD']}`；完整未提交工作区见workspace_status.txt。

## 剩余任务与阻塞

从原213行扣除已实际执行的44个原始call_id，独立取得23例169行，原始标记为GATE_2_CORE。不是根据169人工凑单。gate2_execution_manifest.csv保留全部原字段和顺序，额外标记NOT_EXECUTED。

现有gate1.py及ledger.py硬限定12/44；真实SDK入口拒绝非Gate1Controller。T3协议live_entry_not_enabled=true，静态Q接口没有独立授权实执行适配。因此，在附件“不得修改冻结代码”“不得绕过任何授权控制”的边界下，无法合法执行下一阶段。真实临时描述符拒绝路径已验证，未写true授权、未创建实验运行目录、未导入Gurobi。详细代码行和最小后续范围在execution_entrypoint_gap.md。

本轮只新建审查材料和剩余清单，没有改源码或放宽控制；不伪造Gate 2/T3调用账本、实例结果、Q结果或排序证书。没有进入阶段C的正式协议验收，8次仍未执行。

## 真实计数

|口径|数量|
|---|---:|
|Gate 1历史已执行/本轮重新验收|44|
|Gate 2本轮新增|0|
|T3本轮新增|0|
|原213协议累计|44|
|原协议+T3累计|44|
|本轮Gurobi初始化|0|
|本轮ML fits|0|

Gate 1有限授权保持已关闭，Gate 2/T3均未激活。Gate 1历史12次初始化不计入本轮0次。B0完整域等价NOT_ESTABLISHED，B0条件性数值回归待Gate 2；真实案例数值参数BLOCK、NOVELTY_UNKNOWN不变。

## 停止与后续

本轮已停止等待人工审阅。若继续，需单独允许执行控制层的最小版本化扩展和独立静态验收，再按阶段分别记录授权执行；不需要改变数学模型、风险或任何冻结答案。当前不能建议正式物理模型冻结。

本轮只读脚本最初把阶段文字标签假设为GATE_2，读取原表确认实际为GATE_2_CORE后更正审查断言并保留记录；原表未改、调用算术始终为23/169。该审查脚本记录不涉及模型或求解失败。
''')
    md('delivery_index.md','''
# 阶段性独立验收交付索引

当前综合BLOCK，仅生成实际完成阶段和阻塞证据，不生成未执行的Gate 2/T3结果。

|文件|范围|
|---|---|
|gate1_independent_result_acceptance.md|阶段A独立验收PASS|
|gate1_result_recheck.json / gate1_rechecked_calls.csv|44调用及12例实际证据复查|
|historical_integrity_review.json|20,884项全量SHA|
|baseline_identity.json / workspace_status.txt|Git及未提交工作区/代码/输入/协议身份|
|gate2_execution_manifest.csv|原213清单减已执行44得到的剩余23/169，全部NOT_EXECUTED|
|gate2_authorization_record.json|未激活false，记录收到条件性许可但现有入口不支持|
|execution_entrypoint_gap.md / execution_entrypoint_blocker.json|真实拒绝路径、代码位置及最小后续工作范围|
|theory_evidence_register.csv|仅登记Gate 1范围证据，T3 PENDING|
|decision_extension_interface_status.md|接口已验证/待验证边界|
|b0_regression_status.md|完整域等价未成立，条件性数值回归待后续|
|full_small_instance_validation_report.md|综合阶段报告和实际计数|
|physical_model_freeze_readiness.md|冻结准入暂BLOCK|
|final_acceptance_gate.json|全部最终字段及未执行状态|
|sha256_manifest.csv|本轮交付SHA（不含自身）|
|verification/|零SDK的独立读取/枚举/MPS复核脚本及标签记录|

未生成：gate2_actual_call_ledger.csv、gate2_instance_results.csv、all35数值结果、t3授权及Q结果、t3排序证书，因为对应阶段没有执行。不得把静态枚举35例、Gate 1返回S或8次预期值填作这些数值结果。

Gate 1历史档案原目录保持：docs/b1_p1_gate1_validation/及experiments/b1_p1/gate1_runs/B1-P1-R1-GATE1-001/。本轮无新实验目录、无新真实求解、无ML、无合并。
''')
    files=sorted(p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='sha256_manifest.csv')
    with (OUT/'sha256_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['path','sha256','bytes']);w.writeheader()
        w.writerows(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in files)
    print(json.dumps(dict(Gate1_acceptance=gate['GATE1_INDEPENDENT_ACCEPTANCE'],decision='BLOCK',
        Gate2_planned_instances=23,Gate2_planned_calls=169,new_solver_initializations=0,new_optimize_calls=0,
        original_protocol_cumulative=44,ML_fits=0,delivery_SHA_entries=len(files)),indent=2))

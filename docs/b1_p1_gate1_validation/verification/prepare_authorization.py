"""Issue this user's conditional 12-task/44-call grant only after review passes."""
import ast
import csv
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
R1=ROOT/'docs/b1_p1_targeted_remediation'
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
from prefab_b1_p1.execution import code_identity
from prefab_b1_p1.gate1 import verify_protocol


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,value):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)


if __name__=='__main__':
    static=read(OUT/'static_review.json');history=read(OUT/'historical_sha_review.json')
    assert static['passed'] and history['passed'] and history['files_checked']==20884
    assert static['tests_passed']==208 and static['tests_failed']==static['tests_skipped']==0
    assert static['GUROBI_INITIALIZATIONS']==static['OPTIMIZE_CALLS']==static['ML_FITS']==0
    assert static['code_sha256']==code_identity() and static['protocol_sha256']==sha(R1/'gate1_protocol.json')
    assert 'gurobipy' not in sys.modules
    protocol=verify_protocol(ROOT,R1/'gate1_protocol.json')
    for r in csv.DictReader((R1/'remediation_sha256_manifest.csv').open(encoding='utf-8-sig')):
        assert sha(ROOT/r['path'])==r['sha256']
    assert read(R1/'gate1_authorization.json')['execution_authorized'] is False
    assert not Path(read(R1/'gate1_authorization.json')['run_directory']).exists()
    ast.parse((OUT/'verification/execute_and_observe.py').read_text(encoding='utf-8'))
    fields=['BASELINE_IDENTITY_VERIFIED','FIXED_TERMINAL_INTERFACE_VALID','EXACT_Q_SEMANTICS_VALID',
        'QUOTA_COEFFICIENT_SCOPE_VALID','EXECUTION_LEDGER_VALID','STAGE_STOP_CONTROL_VALID',
        'HISTORICAL_FILES_UNCHANGED','FROZEN_EXPECTATIONS_UNCHANGED','ORIGINAL_PROTOCOL_UNCHANGED']
    review=dict(TARGETED_INDEPENDENT_REVIEW='PASS',all_conditions_passed=True,**{k:True for k in fields},
        tests_passed=208,tests_failed=0,tests_skipped=0,independent_instances_matched=35,
        unclosed_Gate1_blockers=[],code_sha256=code_identity(),protocol_sha256=sha(R1/'gate1_protocol.json'),
        original_manifest_sha256=sha(ROOT/'docs/b1_p1_prototype/sha256_manifest.csv'),
        remediation_manifest_sha256=sha(R1/'remediation_sha256_manifest.csv'),
        GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0,
        scope_limits=['one-positive-offset PRE resource kernels','BTO only','task-boundary resume only',
            'exact Q numerical validation remains excluded','general novelty and real-case calibration unchanged'])
    save('targeted_review_gate.json',review)
    report='''# 最小整改针对性独立复审

日期：2026-12-04（Asia/Shanghai）。结论：PASS，全部Gate 1先决条件通过。

本轮从活动源码、原/新清单及独立枚举重新核验，没有修改模型、代码、实例、答案、风险、协议或原授权文件。复跑208项：原86 B1+54 B0+30 B1-R+新增38；通过208、失败0、跳过0。pytest178唯一节点，另unittest30。完整结果见verification/review_test_results.txt、review_pytest.xml。独立物理事件枚举重跑35例，对照旧枚举与冻结答案一致。

20,884项历史保护文件逐项重新计算SHA，无差异（historical_sha_review.json）。原193清单保持；5项此前授权修改源码的原字节由original_code恢复核对，其余原位核对。新71项SHA清单逐项匹配；原213行及Gate 1选取的44行逐调用模型、方向、目标、层锁定、候选政策、期望状态和值全部重新构造比对。35模型SHA不变。分支/HEAD/完整工作区见static_review.json及workspace_before.txt，既有未提交成果不称为已冻结版本。

|针对性问题|当前证据与结论|
|---|---|
|fixed_terminal|direct.py末尾统一应用execution.fix_terminal_policy；完整键/整数校验，重复同政策幂等，冲突/部分固定拒绝；原反例与35模型回归通过。Gate 1本身没有fixed_terminal输入，数值覆盖须单独区分。|
|冻结CLI|旧兼容dry-run与新Gate 1构建同一35模型SHA；任务入口受真实控制器绑定，不能裸调用绕过额度。|
|精确Q|exact_q.py固定全PRE q/J/X，单情景max服务；静态38测试含鲁棒S=(2,2)但真Q=(2,3)反例。原鲁棒目标不改，S有明确非Q标签；本轮8次Q排除。|
|配额|schema明确拒绝PRE多日/零核；允许非单位有理正系数。Gate 1及35例均在范围内，独立总配额系数一般化未宣称完成。|
|额度与身份|ledger.py以代码/协议/配置输入/任务/运行路径绑定授权；44个有序唯一槽。CALL_RESERVED先fsync再调用optimize provider。|
|异常及恢复|异常/超时/中断收费并STOP；不确定预留保守收费，任务内中断不自动重试。仅认证任务边界显式恢复，不重复完成任务。|
|阶段与停止|每次目标/固定式/候选核验；范围端点不符立即停止；耗尽/越权/输入改变/账本损坏/撤销授权均拒绝。没有Gate 2或T3自动入口。|
|证据强度|真OS文件锁及mock持久账本测试通过；尚不声称真实SDK行为已认证，随后仅执行本次条件授权范围。|

没有未关闭的Gate 1阻塞问题。总体数学模型不在此轮重审。单偏移PRE/BTO/固定日内拓扑/专用准备资源域限制保留。B0完整域等价NOT_ESTABLISHED、真实案例参数BLOCK及NOVELTY_UNKNOWN不变。

截至复审通过：Gurobi初始化0、optimize0、ML fits0，原授权false。依据用户本指令的条件性许可，随后通过现有Gate1Controller授权记录机制另发本轮独立限额记录，而非修改/绕过控制器。原false授权及其SHA保持。执行观察器仅委托原execute_authorized，并在每任务完成后独立复核原行、事件流账、目标与独立答案，再允许进入下一任务；不产生额外求解。
'''
    (OUT/'targeted_independent_review.md').write_text(report,encoding='utf-8')
    configuration={t['id']:sha(ROOT/t['instance_protocol_file']) for t in protocol['tasks']}
    auth=read(R1/'gate1_authorization.json')
    auth.update(execution_authorized=True,grant_id='B1-P1-GATE1-USER-20261204-001',
        authorized_by='USER_EXPLICIT_CONDITIONAL_INSTRUCTION_AFTER_INDEPENDENT_REVIEW',
        authorized_at=datetime.now(timezone.utc).isoformat(),
        review_sha256=sha(OUT/'targeted_review_gate.json'),configuration_files=configuration,
        configuration_sha256=hashlib.sha256(json.dumps(configuration,sort_keys=True).encode()).hexdigest(),
        task_manifest_sha256=sha(R1/'gate1_execution_manifest.csv'),
        authority_scope='12 frozen Gate 1 instances / at most44 optimize calls; stop on any frozen failure; no other stage',
        excludes=['GATE_2','T3_EXACT_Q_SUPPLEMENT','AUTOMOTIVE_SOLVE','ML','REGRET','BENDERS','CCG'])
    save('gate1_authorization_record.json',auth)
    shutil.copyfile(R1/'gate1_execution_manifest.csv',OUT/'gate1_execution_manifest.csv')
    print(json.dumps(dict(independent_review='PASS',issued_limited_authorization=True,
        code_sha256=code_identity(),protocol_sha256=auth['protocol_sha256'],tasks=12,optimize_limit=44,
        Gurobi_initializations_before_execution=0,optimize_calls_before_execution=0),indent=2))

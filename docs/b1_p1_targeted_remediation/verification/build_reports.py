"""Assemble the remediation evidence without touching any original delivery."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
from prefab_b1_p1.execution import code_identity


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(name,data):(OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def md(name,text):(OUT/name).write_text(text.strip()+'\n',encoding='utf-8')
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode('utf-8','replace').rstrip('\r\n')
def link(path,needle):
    lines=(ROOT/path).read_text(encoding='utf-8').splitlines()
    line=next(i for i,s in enumerate(lines,1) if needle in s)
    return f'`{path}:{line}`'


if __name__=='__main__':
    baseline=read(OUT/'baseline_identity.json');history=read(OUT/'historical_integrity.json')
    reg=read(OUT/'verification/regression_summary.json');entry=read(OUT/'verification/entrypoint_checks.json')
    protocol=read(OUT/'gate1_protocol.json');old=ROOT/'docs/b1_p1_prototype'
    assert reg['passed'] and reg['original_tests_passed']==170 and reg['targeted_tests']==38
    assert reg['pytest_failures']==reg['pytest_skipped']==reg['unittest_failures']==reg['unittest_errors']==reg['unittest_skipped']==0
    assert history['historical_files']==20884 and not history['historical_mismatches'] and entry['passed']
    assert protocol['code_sha256']==code_identity()
    for p in [old/'execution_authorization.json',OUT/'gate1_authorization.json',OUT/'gate1/execution_authorization.json']:
        assert read(p)['execution_authorized'] is False
    preserved=read(OUT/'preserved_inputs.json')
    assert all(sha(ROOT/r['path'])==r['sha256'] for r in preserved)
    mapping=rows(OUT/'source_change_mapping.csv');assert len(mapping)==5
    for r in mapping:
        assert sha(ROOT/r['path'])==r['after_sha256'] and sha(ROOT/r['original_archive'])==r['before_sha256']
    mapped={r['path']:r for r in mapping}
    originals=rows(OUT/'original_delivery_manifest.csv');assert len(originals)==193
    assert sha(old/'sha256_manifest.csv')==sha(OUT/'original_delivery_manifest.csv')==baseline['original_manifest_sha256']
    for r in originals:
        path=ROOT/r['path'] if r['path'] not in mapped else ROOT/mapped[r['path']]['original_archive']
        assert sha(path)==r['sha256']
    parity=rows(OUT/'frozen_35_model_parity.csv');assert len(parity)==35
    assert all(r['old_model_sha256']==r['new_model_sha256'] for r in parity)
    branch=git('branch','--show-current');head=git('rev-parse','HEAD')
    assert branch==baseline['Git']['branch'] and head==baseline['Git']['HEAD']
    status=git('-c','core.quotepath=false','status','--porcelain','--untracked-files=all')
    def outside(text):
        return {s for s in text.splitlines() if not any(s[3:].startswith(p) for p in (
            'docs/b1_p1_targeted_remediation/','src/prefab_b1_p1/','tests/test_b1_p1_remediation.py'))}
    delta=sorted(outside(status)^outside(baseline['Git']['status']));assert not delta,delta
    (OUT/'final_workspace_status.txt').write_text(status+'\n',encoding='utf-8')
    save('final_identity_audit.json',dict(branch=branch,HEAD=head,code_sha256=code_identity(),implementation_revision='B1-P1-R1',
        input_schema_version='B1-P1-0.1',mathematical_spec='B1R.01-B1R.39',baseline_is_uncommitted_worktree=True,
        preserved_input_count=len(preserved),preserved_input_mismatches=[],original193_reconstructable=True,
        original193_manifest_unchanged=True,legitimate_source_changes=len(mapping),unchanged_model_fingerprints=35,
        historical20884_full_scan_result='historical_integrity.json',outside_scope_git_status_delta=delta,
        production_run_directory_exists=Path(read(OUT/'gate1_authorization.json')['run_directory']).exists()))
    assert not read(OUT/'final_identity_audit.json')['production_run_directory_exists']
    fixed=link('src/prefab_b1_p1/execution.py','def fix_terminal_policy')
    builder=link('src/prefab_b1_p1/direct.py',"if 'fixed_terminal' in d:")
    policy=link('src/prefab_b1_p1/exact_q.py','def first_stage_policy')
    qbuild=link('src/prefab_b1_p1/exact_q.py','def build_exact_q')
    qcert=link('src/prefab_b1_p1/exact_q.py','def evaluate_with_session')
    kernels=link('src/prefab_b1_p1/schema.py',"if a['phase']=='PRE' and")
    quota=link('src/prefab_b1_p1/direct.py',"m.row(f'quota|")
    ranges=link('src/prefab_b1_p1/execution.py','def policy_set_queries')
    controller=link('src/prefab_b1_p1/ledger.py','class Gate1Controller')
    invoke=link('src/prefab_b1_p1/ledger.py','def invoke(')
    live=link('src/prefab_b1_p1/execution.py','def execute_authorized')
    md('fixed_terminal_interface_audit.md',rf'''
# fixed_terminal 接口整改

结论：PASS（终端库存固定语义）；完整第一阶段固定使用独立FULL-PRE契约。

## 调用链和变更

原版保存在`original_code/`。此前`synthetic.build_case`调用`build_direct`后再固定，直接调用`build_direct`却静默忽略`instance.fixed_terminal`。当前由{builder}统一调用{fixed}；包装入口仅委托构建器，避免重复固定。同一模型重复固定相同政策幂等，冲突政策拒绝。仅接受完整终端状态键集合及非负整数数量；缺键、多键、布尔、分数、负值均拒绝。

数学语义为每个可保护状态$s$增加$X_s=\bar X_s$。该约束固定风险揭示库存，不固定采购/加工/运输数量$q$或准备期库存轨迹$J$；不能据此声称完整第一阶段政策已固定。

## 回归证据

`tests/test_b1_p1_remediation.py::InterfaceTests`覆盖原忽略参数反例、直接与包装构建器一致、固定幂等、冲突拒绝和输入资格。原先忽略固定政策时能够通过的服务3见证，在新增固定约束下被精确行残差检查拒绝。

全部35例通过`frozen_35_model_parity.csv`逐例证明原包装入口的矩阵、目标和模型指纹不变，原35例答案与文件哈希不变。通用入口修复没有改变BOM、释放、时间、库存平衡或正常运营机制。

## 防止跨风险重新优化准备行为

精确Q必须调用`exact_q.first_stage_policy`与`build_exact_q`，固定全部PRE列$q,J,X$；相同$X$下改变准备时间或流量也不允许。相同终端库存是否足以确定追索是特定数学假设下的问题，不作为本接口省略完整政策固定的理由。未支持部分终端固定；不得静默补零。
''')
    md('exact_q_evaluation_contract.md',rf'''
# 精确Q静态评价契约

## 三类服务值

$$Q(x,\omega)=\max_{{y_\omega\in Y(x,\omega)}}S(x,y_\omega),\qquad V(x)=\min_\omega Q(x,\omega).$$

鲁棒第一层目标$V^*$、鲁棒代表解实现的$S_\omega$、固定完整政策的$Q(x,\omega)$分别记录。max–min仅要求各$S_\omega\ge V$；非最坏场景无须达到其独立最优。`execute_layers`成功输出的`scenario_services`明确标为`ROBUST_SOLUTION_ACHIEVED_SERVICE_NOT_EXACT_Q`。

冻结T3左政策的精确预期是$(2,3)$，但服务2、成本3的合法鲁棒见证可返回$(2,2)$。后者不能证明风险并列。该反例已纳入测试，未改动原词典序经济目标。

## 调用契约与身份

1. {policy}：传入已构建原模型、全部且仅PRE列的精确整数赋值及非空来源身份；检查有限界、所有准备平衡/库容/配额/预算/终端固定行。输出实例哈希、PRE约束签名、完整$q,J,X$及政策ID。政策快照本身不是Q认证。
2. {qbuild}：验证政策哈希、源实例和准备约束一致，仅选一个已知情景；固定每个PRE列，保留同一物理/费用预算约束，只设置单情景服务最大化。风险后用途分配仍可按情景调整。原鲁棒模型及其两层目标不变；独立Q规格没有再次优化准备费用。
3. {qcert}：一次注入式session调用，先保存原记录。只有OPTIMAL、gap=0、完整整数见证、原始有理系数行及固定PRE行无残差、目标与界匹配，才可输出`EXACT_Q_CERTIFIED`。同时保留政策、情景、模型身份和原记录。TIME_LIMIT、MEM_LIMIT、SUBOPTIMAL、UNKNOWN等保留NULL；不可行是`FIXED_FIRST_STAGE_RECOURSE_INFEASIBLE`且Q=NULL，绝非零服务。

`eta`为鲁棒辅助列，并非物理第一阶段决策；单情景规格保留它不改变服务最大值（可取0）。所有PRE物理列均由显式等式固定。越界、缺失列、POST混入、改动来源或准备轨迹均拒绝。

## 独立8次补充协议

|实例|固定PRE列数|R1预期Q|R2预期Q|验证目的|
|---|---:|---:|---:|---|
|T3_flip_left|13|2|3|左政策风险关键性|
|T3_flip_right|13|3|2|与左政策构成严格翻转|
|T3_shared_mask|13|1|1|共同组件遮蔽|
|T3_third_cap|13|2|2|第三物料截断|

完整政策ID、来源见证SHA、单情景模型SHA与预期值在`t3_exact_q_supplemental_manifest.csv`，政策快照和模型规格在`supplemental/`。依据为原冻结实例、B1-R T3性质及独立有限枚举`docs/b1_p1_independent_acceptance/finite_reference_audit.json`。本轮重跑该独立枚举35例，结果保持一致。

原213次清单没有这些“固定全部PRE + 单情景独立max服务”目标；原T3鲁棒调用不能复用为独立Q最优性证书。可认证求解结果复用数0。精确Q补充上限8次，每个单元一次，不加入Gate 1的44次。参数继承原T3协议（单worker、Threads1、Seed0、30秒、软1GB/硬2GB、gap0和原容差）；这些是求解器环境限制，不保证Python进程总内存。

补充协议`execution_authorized=false`且`live_entry_not_enabled=true`。本轮仅生成静态规格和注入式mock认证分支测试，没有真实Q求解标签，没有启用额外实求解入口。后续需独立复审和授权，不得通过Gate 1执行器自动运行。

## 后续研究接口保护

保留完整政策固定、情景相关共享组件分配、统一预算、独立单情景目标构建能力。服务保障/后悔目标需要独立规格、认证和授权；本轮没有实现后悔决策，亦不据此宣称其原创性或优势。
''')
    md('quota_coefficient_scope.md',rf'''
# 总配额系数适用范围

结论：Gate 1及原35例适用范围PASS；一般独立总配额系数、PRE多日占用核尚不支持，显式拒绝，不宣称一般化实现完成。

B1-R.07允许日资源核$k_{{he}}(d)$与总配额系数$\bar k_{{he}}$分别给定：

$$\sum_{{e,t}}\bar k_{{he}}q^P_{{et}}\le K_h^P.$$

现原型{quota}使用：

$$\widehat k_{{he}}=\sum_d k_{{he}}(d),\qquad \sum_{{e,t}}\widehat k_{{he}}q^P_{{et}}\le K_h^P.$$

单位为资源消耗量/活动单位（系数）与资源消耗量（配额），不能自动视为企业真实剩余产能。若跨日核表示机器日，核的求和单位就不能混同启动批次数。为避免静默采用不匹配语义，{kernels}现在要求每个PRE活动—资源映射恰有一个正系数偏移；无资源消耗须省略该资源映射。空核、显式零核、多偏移PRE核拒绝。POST占用核资格和尾部逻辑保持原样。

该限制不是“仅支持单位系数”：正有理非单位系数可用，测试明确验证$2/3$在配额行正确出现。允许偏移仍受原资源接口及合法时间检查约束；总配额按活动全部准备量记账。独立$\bar k$不是可偷偷传入的参数；schema拒绝未知字段，不会忽略。

原35例和Gate 1的12例PRE核均在该规范子类内；模型指纹35/35未变，原170检查通过。未来一般BOM本身未被此校验禁止，但如需多日准备资源占用或独立于日核的总配额，必须单独扩展数据契约及其数学/时间单位验证，不能沿用本次PASS结论。

本轮选择限制输入范围而未改动核心数学规格、正常资源竞争或冻结实例。对应测试：多日拒绝、非单位有理数支持、零消耗规范表示、35模型指纹一致。
''')
    counts=Counter(r['task_id'] for r in protocol['calls'])
    task_table='\n'.join(f"|{t['id']}|{counts[t['id']]}|{t['expected_outcome']}|" for t in protocol['tasks'])
    md('staged_execution_ledger_audit.md',f'''
# Gate 1执行账本与停止控制

结论：静态及mock控制检查PASS。实际执行授权false，真实阶段未启动。

## 冻结范围与身份

从原`docs/b1_p1_independent_acceptance/staged_solver_call_manifest.csv`严格取GATE_1行，保留原调用ID；12任务、44调用，原213次协议完全不改，其余23例169次仍不授权。每个调用冻结实例/模型/目标层/方向/目标表达/已有层锁定/候选政策/预期状态/独立值。见`gate1_execution_manifest.csv`与`gate1_protocol.json`。

|任务顺序|调用上限|预期最终状态|
|---|---:|---|
{task_table}

## 实现与约束

控制器{controller}使用运行目录内持久`ledger.jsonl`哈希链，Windows采用`msvcrt`实际文件锁，句柄释放或进程死亡时由OS释放锁，不删除锁文件。授权绑定当前代码SHA、协议SHA、12个任务ID、44上限、grant/run身份、具体运行路径及签署信息。更换输出目录不能重置额度。输入和授权在每次调用前重新核验。

{invoke}先持久写入并fsync `CALL_RESERVED`，随后才允许provider触发一次optimize。异常、超时、中断和非预期终止均占用已预留额度，并冻结后续执行。进程在预留之后崩溃而调用是否真正到达求解器未知时，报告`uncertain_reserved_call`，保守占用该额度；不把未知次数冒称为已观察实际次数，也不重置为0。

每个结果独占文件、SHA链关联；任务完成需核对目标、坐标范围、完整联合政策集合以及日志、基础/逐调用MPS、模型规格、身份、结果和归档清单。恢复时再次复核所有已完成任务的档案SHA。账本损坏、丢失但仍有既有运行证据、输入变更、归档日志损坏均拒绝继续；不截断或自动修复。

实求解入口{live}要求真实控制器及绑定任务，授权门通过后才可能导入SDK。旧裸入口不能绕过账本。账本与SDK适配器均执行调用上限；44次用尽不允许第45次，不转移空余额度，不进入Gate 2，不执行T3补充。

## 停止点与恢复边界

每次调用认证或预期值不符立即停止；{ranges}在每个min/max范围值返回时即检查，不能等全部查询之后再判错。未预期INFEASIBLE、非OPTIMAL、gap/残差/界不符均停止。预先冻结的不可行实例只允许其INFEASIBLE状态，服务/费用均NULL。

仅允许已完成且完整归档的任务边界主动暂停，再通过显式`--resume`恢复。成功任务直接跳过，已完成全部阶段的重复启动不产生调用。任务内部中断或不确定预留不自动重放，保留证据并要求独立恢复审查；这项有意限制避免重复求解和超过44次，不宣称具有任意层内自动恢复能力。持续性错误保持STOP，不自动试用未耗额度。

mock覆盖正常完整44次、额度耗尽、重复/越权、假控制器、缺失/撤销授权、异常/超时/中断、任务边界恢复、未决预留、账本运行中损坏、账本丢失、结果日志损坏、输入改变、错误目标及真实OS锁竞争。证据在新增测试和`verification/regression_summary.json`。所有模拟运行/模拟true授权都在临时目录，生产授权始终false。

## 待真实执行阶段验证

Gurobi13.0.1的安装、license、真实日志/MPS及精确认证尚未实测，按本轮禁用求解器边界保留UNTESTED。资源参数沿用每实例原协议，不把环境内存参数解释为进程总内存保证。本次没有修改任何资源或科研参数。
''')
    md('regression_test_report.md','''
# 无求解器回归报告

实际检查208项全部通过，失败0，跳过0：原B1-P1 86、B0 54、B1-R理论30，新增接口/账本38。pytest收集178个唯一节点（140原有+38新增），另由unittest执行原B1-R理论30；没有重复节点或将参数内断言另计为测试。

执行：`python -B docs/b1_p1_targeted_remediation/verification/run_verification.py`。完整输出`verification/regression_test_results.txt`、JUnit `verification/pytest_results.xml`及机器汇总`verification/regression_summary.json`。SDK导入阻断器未观察到任何导入尝试，Gurobi模块未加载。

另独立重跑原物理事件有限枚举器35例（只导入其函数，不运行会改写旧目录的main），与旧独立答案全部一致；此35例一致性复核不重复计入208单元检查。35模型矩阵/目标/元数据指纹与旧manifest相同。未修改原测试代码、实例、预期目标、风险或理论文件。

额外四项CLI契约检查（新dry-run、旧兼容dry-run、未启动状态、false授权拒绝）见`verification/entrypoint_checks.json`，均通过，同样不混入208测试计数。正式运行目录未创建。

开发中首次完整回归的测试断言已通过，但报告计数器漏识别JUnit的`tests.`前缀，导致分类显示0。保留`verification/development_counting_issue.json`，修正统计代码后重新完整执行得到上述208；没有修改任何测试期望值来通过检查。

历史20,884项SHA全量扫描通过，见`historical_integrity.json`。原193清单字节不变，其中5项授权修改的源文件原字节已在`original_code/`保留，其余原交付仍原位匹配；不可将“193项原位均不变”作为整改后的结论。`source_change_mapping.csv`逐项关联改前/改后哈希。最终再核验所有登记保护输入、5项映射及193原交付的原位或备份可恢复性。

未执行：真实Gurobi初始化、Gate 1/Gate 2、T3实求解、汽车网络优化、ML。它们不计为通过，也不计为跳过单元测试。Gurobi初始化=0、optimize=0、ML fits=0。模拟session的调用次数属于测试，不是Gurobi调用或精确科研标签。
''')
    decision=dict(decision='PASS_TO_GATE_1',BASELINE_IDENTITY_VERIFIED='PASS',FIXED_TERMINAL_INTERFACE_VALID='PASS',
        EXACT_Q_SEMANTICS_VALID='PASS_STATIC_CONTRACT_ONLY',QUOTA_COEFFICIENT_SCOPE_VALID='PASS_DECLARED_RESTRICTED_SCOPE',
        EXECUTION_LEDGER_VALID='PASS_STATIC_AND_MOCK',STAGE_STOP_CONTROL_VALID='PASS_STATIC_AND_MOCK',
        FROZEN_EXPECTATIONS_UNCHANGED=True,HISTORICAL_FILES_UNCHANGED=True,ORIGINAL_PROTOCOL_UNCHANGED=True,
        STATIC_TESTS_PASSED=208,STATIC_TESTS_FAILED=0,STATIC_TESTS_SKIPPED=0,GATE1_INSTANCE_COUNT=12,
        GATE1_OPTIMIZE_LIMIT=44,T3_SUPPLEMENTAL_OPTIMIZE_LIMIT=8,
        B0_FULL_FEASIBLE_REGION_EQUIVALENCE='NOT_ESTABLISHED',REAL_CASE_PARAMETER_STATUS='BLOCK',NOVELTY_STATUS='NOVELTY_UNKNOWN',
        EXECUTION_AUTHORIZED=False,GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0,
        implementation_revision='B1-P1-R1',code_sha256=code_identity(),gate1_protocol_sha256=sha(OUT/'gate1_protocol.json'),
        T3_live_entry_enabled=False,T3_certified_reuse=0,numerical_certification=False,B1R_formally_frozen=False,
        admission_scope='Technical eligibility to request explicit Gate 1 authorization only; stop for independent review.',
        residual_limits=[
            dict(issue='General independent quota coefficients and multi-day PRE kernels unsupported',severity='OUT_OF_GATE1_SCOPE',status='RESTRICTED_AND_REJECTED'),
            dict(issue='Real solver/version/license and numerical certification',severity='PENDING_FUTURE_AUTHORIZED_GATE',status='UNTESTED'),
            dict(issue='Within-task crash recovery',severity='FAIL_CLOSED_LIMITATION',status='INDEPENDENT_RECOVERY_REVIEW_REQUIRED'),
            dict(issue='T3 eight exact Q solves',severity='SEPARATE_AUTHORIZATION',status='STATIC_SPECIFICATION_ONLY'),
            dict(issue='Real-case numeric calibration and novelty',severity='RESEARCH_LIMITATION',status='BLOCK_AND_NOVELTY_UNKNOWN_RETAINED')])
    save('gate1_readmission.json',decision)
    md('targeted_remediation_report.md',f'''
# B1-P1最小整改与Gate 1再准入

日期：2026-12-04（Asia/Shanghai）。决定：**PASS_TO_GATE_1**。

仅表示具备申请Gate 1有限求解授权的技术条件；当前没有执行授权，没有数值认证，B1-R未正式冻结。完成本轮后停止，等待独立复审和人工授权。

## 基线和版本保护

分支`{branch}`；HEAD `{head}`。数学依据仍为`docs/b1_architecture_refinement/02_refined_complete_model.md`的B1R.01–39；原型输入schema仍B1-P1-0.1，新实现修订B1-P1-R1。工作区包含大量未提交历史成果，不能把当前候选工作区称为已冻结Git版本。完整既有状态见`baseline_identity.json`，整改后见`final_workspace_status.txt`；本轮范围之外Git状态差异0。

旧代码身份`{baseline['original_code_identity']}`；新代码身份`{code_identity()}`。原193项清单SHA `{baseline['original_manifest_sha256']}`，原文件及副本字节均保持。10个原源文件全部备份，实际改动其中5个；另新增exact_q、ledger、gate1三个源文件和一个针对性测试文件，详见变更映射及本轮SHA清单。没有将旧未提交成果混为新开发，也没有提交或合并PR。

## 遗留问题处置

|问题|最小处理|Gate 1结论|证据|
|---|---|---|---|
|通用构建器忽略fixed_terminal|统一构建入口生成固定行，包装器不重复固定|关闭|fixed_terminal_interface_audit.md|
|鲁棒代表解各情景服务被误读为精确Q|显式来源标记；完整PRE固定单情景max服务静态契约|语义关闭，真实数值未执行|exact_q_evaluation_contract.md|
|总配额与日核一般化范围|支持正有理非单位单偏移；其他PRE核拒绝|限定范围内关闭|quota_coefficient_scope.md|
|全局额度、恢复与停止控制|12任务44槽持久账本，身份绑定和失败停止|静态/mock关闭|staged_execution_ledger_audit.md|
|范围值不符后仍继续求解|每次端点返回立即核验|关闭|新增range mismatch测试|
|额外T3八次Q|独立8单元、全PRE政策/单情景规格及预期值|单独冻结待审，未加入Gate 1|t3_exact_q_supplemental_manifest.csv|

## 验证和边界

原170+新增38=208检查通过，失败0、跳过0；35例独立枚举一致，35模型指纹一致，20,884历史文件SHA无差异，原213次协议及35答案未改。原193清单的5项源文件有授权整改，因此通过原字节备份重建旧交付，不能说全部193活动文件原位不变。

Gate 1真实调用0，T3真实调用0，Gurobi初始化0，ML fits0。生产授权false，真实运行目录不存在。原B0完整可行域等价仍NOT_ESTABLISHED，真实案例参数BLOCK，NOVELTY_UNKNOWN。没有修改核心数学规格、风险、理论结论、B0/U0或历史结果，没有实现后悔模型、Benders/C&CG或训练方法。

## 尚未解除的限制

多日PRE核及独立总配额系数不在本次实现范围；需要时另行扩展并验证。当前恢复只支持已认证任务边界，任务内部异常保留额度后阻断。真实求解器、license和精确求解证据未测试；8次T3补充也尚无授权和实执行入口。本轮PASS不解除上述边界。

最终逐项字段见`gate1_readmission.json`，证据定位见`delivery_index.md`。
''')
    md('execution_commands.md',r'''
# 实际入口及权限

以下路径/参数已通过无SDK检查，记录见`verification/entrypoint_checks.json`。当前授权false，禁止将其改为true后自行运行。此文件不提供或执行授权命令。

```powershell
Set-Location -LiteralPath '<REPOSITORY_ROOT>'
$env:PYTHONPATH = 'src'
python -B -m prefab_b1_p1.gate1 dry-run --root . --protocol docs/b1_p1_targeted_remediation/gate1_protocol.json --authorization docs/b1_p1_targeted_remediation/gate1_authorization.json
python -B -m prefab_b1_p1.cli dry-run --directory docs/b1_p1_targeted_remediation/gate1
python -B -m prefab_b1_p1.gate1 status --protocol docs/b1_p1_targeted_remediation/gate1_protocol.json --run-directory experiments/b1_p1/gate1_runs/B1-P1-R1-GATE1-001
```

以下正式入口本轮仅验证false授权会在SDK导入及创建运行目录之前拒绝。未来必须另行明确授权并填齐绑定代码/协议/任务/额度/运行路径的独立授权身份，本轮不能执行优化：

```powershell
python -B -m prefab_b1_p1.gate1 run --root . --protocol docs/b1_p1_targeted_remediation/gate1_protocol.json --authorization docs/b1_p1_targeted_remediation/gate1_authorization.json --run-directory experiments/b1_p1/gate1_runs/B1-P1-R1-GATE1-001
```

未来如在已认证任务边界显式暂停，恢复使用同一命令附加`--resume`。`--stop-after-tasks 1`可在下一个完整认证任务后暂停，不改变44次总额度；其行为已由临时目录mock集成测试覆盖。任务内部中断、未知预留、未认证结果或持续错误不能用`--resume`自动重跑，必须独立审查。不得更换输出目录绕过账本。Gate 2、8次T3补充均无此入口授权。
''')
    md('delivery_index.md','''
# B1-P1-R1交付索引

全部在本仓库`docs/b1_p1_targeted_remediation/`；可从`gate1_readmission.json`开始复审。

|要求|文件|
|---|---|
|整改报告及范围|targeted_remediation_report.md|
|终端固定接口|fixed_terminal_interface_audit.md|
|精确Q及8次审查|exact_q_evaluation_contract.md|
|资源系数适用范围|quota_coefficient_scope.md|
|额度与停止审计|staged_execution_ledger_audit.md|
|Gate 1逐调用清单|gate1_execution_manifest.csv|
|独立T3清单|t3_exact_q_supplemental_manifest.csv|
|回归报告|regression_test_report.md|
|版本化SHA|remediation_sha256_manifest.csv（不含自身，无递归自哈希）|
|准入判定|gate1_readmission.json|
|本索引|delivery_index.md|

支持证据：`baseline_identity.json`、`final_identity_audit.json`、`final_workspace_status.txt`、`historical_integrity.json`、`preserved_inputs.json`、`source_change_mapping.csv`、`original_delivery_manifest.csv`、`original_code/`、`frozen_35_model_parity.csv`。

执行控制：`gate1_protocol.json`、`gate1_authorization.json`（false）、兼容只读dry-run目录`gate1/`、`execution_commands.md`。T3独立协议：`t3_exact_q_supplemental_protocol.json`、`supplemental/policies/`及`specifications/`，未开实执行入口。

代码：`src/prefab_b1_p1/`，新模块exact_q.py、ledger.py、gate1.py；改动原5文件见映射。新测试`tests/test_b1_p1_remediation.py`。

完整验证输出：`verification/regression_summary.json`、`regression_test_results.txt`、`pytest_results.xml`、`independent35_regression.json`、`entrypoint_checks.json`。复核脚本均在`verification/`，不得运行旧报告生成main覆盖历史交付。`protect_baseline.py before`为已完成的原始备份步骤，禁止再次运行；after可独立复查历史哈希。

原数学规格、原193清单、35实例、213协议、B0/U0、历史独立验收及理论均保留；本轮manifest覆盖活动代码、新测试、完整本轮目录（除自身及缓存）。所有PASS仅属无求解器准入检查。
''')
    files=sorted(set([*(ROOT/'src/prefab_b1_p1').glob('*.py'),ROOT/'tests/test_b1_p1_remediation.py',
        *(p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='remediation_sha256_manifest.csv')]))
    with (OUT/'remediation_sha256_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['path','sha256','bytes']);w.writeheader()
        w.writerows(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in files)
    checked=rows(OUT/'remediation_sha256_manifest.csv')
    assert all(sha(ROOT/r['path'])==r['sha256'] for r in checked)
    print(json.dumps(dict(decision=decision['decision'],checks_passed=208,manifest_files=len(checked),code_sha256=code_identity(),
        historical_files_unchanged=20884,gate1_instances=12,gate1_limit=44,separate_T3_limit=8,execution_authorized=False,
        GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0),indent=2))

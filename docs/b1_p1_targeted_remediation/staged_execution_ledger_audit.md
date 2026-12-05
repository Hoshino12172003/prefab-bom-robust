# Gate 1执行账本与停止控制

结论：静态及mock控制检查PASS。实际执行授权false，真实阶段未启动。

## 冻结范围与身份

从原`docs/b1_p1_independent_acceptance/staged_solver_call_manifest.csv`严格取GATE_1行，保留原调用ID；12任务、44调用，原213次协议完全不改，其余23例169次仍不授权。每个调用冻结实例/模型/目标层/方向/目标表达/已有层锁定/候选政策/预期状态/独立值。见`gate1_execution_manifest.csv`与`gate1_protocol.json`。

|任务顺序|调用上限|预期最终状态|
|---|---:|---|
|no_risk|3|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|
|multilevel|3|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|
|shared_component|3|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|
|multi_input_output|3|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|
|window_0|5|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|
|window_1|5|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|
|T1_base|9|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|
|BTO_release|3|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|
|locked_release|5|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|
|hard_storage_infeasible|1|ROBUST_INFEASIBLE|
|plan_FIXED|1|ROBUST_INFEASIBLE|
|plan_UPPER|3|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|

## 实现与约束

控制器`src/prefab_b1_p1/ledger.py:134`使用运行目录内持久`ledger.jsonl`哈希链，Windows采用`msvcrt`实际文件锁，句柄释放或进程死亡时由OS释放锁，不删除锁文件。授权绑定当前代码SHA、协议SHA、12个任务ID、44上限、grant/run身份、具体运行路径及签署信息。更换输出目录不能重置额度。输入和授权在每次调用前重新核验。

`src/prefab_b1_p1/ledger.py:232`先持久写入并fsync `CALL_RESERVED`，随后才允许provider触发一次optimize。异常、超时、中断和非预期终止均占用已预留额度，并冻结后续执行。进程在预留之后崩溃而调用是否真正到达求解器未知时，报告`uncertain_reserved_call`，保守占用该额度；不把未知次数冒称为已观察实际次数，也不重置为0。

每个结果独占文件、SHA链关联；任务完成需核对目标、坐标范围、完整联合政策集合以及日志、基础/逐调用MPS、模型规格、身份、结果和归档清单。恢复时再次复核所有已完成任务的档案SHA。账本损坏、丢失但仍有既有运行证据、输入变更、归档日志损坏均拒绝继续；不截断或自动修复。

实求解入口`src/prefab_b1_p1/execution.py:137`要求真实控制器及绑定任务，授权门通过后才可能导入SDK。旧裸入口不能绕过账本。账本与SDK适配器均执行调用上限；44次用尽不允许第45次，不转移空余额度，不进入Gate 2，不执行T3补充。

## 停止点与恢复边界

每次调用认证或预期值不符立即停止；`src/prefab_b1_p1/execution.py:100`在每个min/max范围值返回时即检查，不能等全部查询之后再判错。未预期INFEASIBLE、非OPTIMAL、gap/残差/界不符均停止。预先冻结的不可行实例只允许其INFEASIBLE状态，服务/费用均NULL。

仅允许已完成且完整归档的任务边界主动暂停，再通过显式`--resume`恢复。成功任务直接跳过，已完成全部阶段的重复启动不产生调用。任务内部中断或不确定预留不自动重放，保留证据并要求独立恢复审查；这项有意限制避免重复求解和超过44次，不宣称具有任意层内自动恢复能力。持续性错误保持STOP，不自动试用未耗额度。

mock覆盖正常完整44次、额度耗尽、重复/越权、假控制器、缺失/撤销授权、异常/超时/中断、任务边界恢复、未决预留、账本运行中损坏、账本丢失、结果日志损坏、输入改变、错误目标及真实OS锁竞争。证据在新增测试和`verification/regression_summary.json`。所有模拟运行/模拟true授权都在临时目录，生产授权始终false。

## 待真实执行阶段验证

Gurobi13.0.1的安装、license、真实日志/MPS及精确认证尚未实测，按本轮禁用求解器边界保留UNTESTED。资源参数沿用每实例原协议，不把环境内存参数解释为进程总内存保证。本次没有修改任何资源或科研参数。

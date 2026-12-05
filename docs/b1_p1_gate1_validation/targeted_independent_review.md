# 最小整改针对性独立复审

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

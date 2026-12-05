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

分支`v2.5-phase1-numerical-certification`；HEAD `02143f46cab6e6a173a0f495e21b20d21311096f`。数学B1R.01–39，schema B1-P1-0.1，代码修订B1-P1-R1；代码SHA `aa447dd8718ad9265c78db18426129c7d45bbb075502b2f3820e027dd6faffe0`。工作区仍包含未提交历史成果，不称为Git正式冻结版本；当前状态见workspace_status.txt。

Gate 1验收通过不自动证明下一阶段已有可用执行器；阶段B的执行准入缺口另见execution_entrypoint_gap.md。

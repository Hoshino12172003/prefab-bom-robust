# A线物理核心独立验收

结论：FULL_SMALL_INSTANCE_INDEPENDENT_ACCEPTANCE=PASS。本轮新的只读审查脚本逐调用重新读取44+169+8=221次原始结果，核对实际MPS、整数域/界、原始矩阵、目标方向/固定层、全PRE固定政策、物料平衡及独立事件重放。35例的独立答案与前轮由不同审阅者签署的Gate2/T3结果证书核对，均一致；所有活动授权false。本轮Gurobi初始化0、optimize0、ML0。

原协议213次包含205个OPTIMAL调用和8个INFEASIBLE调用；后者为2个整例预期不可行负例及6个不在最优集合的联合政策成员排除。不能把后6个当作整例失败，也不能把前2个记为零服务。额外8个固定完整PRE单情景调用均EXACT_Q_CERTIFIED，Q序列2,3,3,2,1,1,2,2；普通max–min实现S未被混同为精确Q。

验收脚本没有调用旧报告生成main或重求解。physical_acceptance_checks.json为本轮逐调用记录；historical_integrity.json为20,884项全量SHA；旧执行扩展825项交付SHA逐项匹配。新冻结为内容寻址工作区快照，不将Git HEAD误称为覆盖所有未提交历史文件的正式版本。

数值验收仅覆盖预先冻结的有限实例和声明域，不构成一般多级网络正确性、理论原创性或实际参数有效性的普遍证明。

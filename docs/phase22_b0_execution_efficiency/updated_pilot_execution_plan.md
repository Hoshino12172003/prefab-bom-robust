# 完整Pilot分批计划（未授权）

保持66优化、220固定评价、3条件性集合诊断，共289个冻结任务。任务分配及最大调用数见pilot_batch_task_plan.csv和pilot_batch_summary.csv。先按研究主题M1可达性、M2消融、M3风险匹配/固定政策、M4经济敏感性、M5模型比较，再将任何后置来源依赖提前；不以旧stage标签误替主题，不重复任务。

身份初核可复用10个旧锚点：OPT_001, OPT_002, OPT_003, OPT_004, OPT_006, OPT_007, OPT_014, OPT_025, EVAL_166, EVAL_167。仅ELIGIBLE；批次启动须重新核验源checkpoint、全部文件SHA、任务/模型/上下文/数学参数/认证器身份。执行配置不同必须证明仅白名单和计时包装变化，不能仅凭Q相同复用。补充XC任务不自动冒充冻结220格任务。

每批先确认输入哈希和资源门，单worker，原TimeLimit30秒、SoftMemLimit1GB、MemLimit2GB及数值容差；完整每阶段原始见证/MPS/证书/日志/checkpoint保留。Gurobi内存限额不是Python树绝对上限。阶段可恢复点和SOLVER_RUNNING失败闭锁沿用冻结实现，不自动重求解。KEY仅在原预定义小盒条件满足时执行，不遍历大盒。

本轮模型均单风险；55场景低开销总运行时间尚未实测，不能承诺完整Pilot耗时。建议每批独立授权、评审吞吐量和资源后再启动下一批。此文件不授权Batch1或任何完整Pilot。

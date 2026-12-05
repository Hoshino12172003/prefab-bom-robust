# Oracle pilot 执行阻断与已认证范围诊断

ORACLE_PILOT_EXECUTION: BLOCKED；EXACT_MATRIX_CERTIFICATION: PARTIAL。

认证61/98格，7历史复用、54新增；本次恢复执行52格，已有10格checkpoint SHA未改变。8/14政策具有完整六风险+NR目录。

|风险族|有效/计划|正损失|零损失|激活率|loss min/median/max（vehicle）|
|---|---:|---:|---:|---:|---|
|["L1"]|18/28|18|0|1.0|237 / 474.0 / 711|
|["L2"]|18/28|9|9|0.5|0 / 118.5 / 237|
|["L3"]|16/28|8|8|0.5|0 / 8.0 / 217|

全六风险目录：28个policy pair，0对存在strict reversal，worst set变更0对，互不相交worst switch 0对，worst-set diversity=1。

静态Catalog推荐：8个完整政策，真实最坏命中7，regret均值=59.25、最大=474 vehicle，零regret政策数=7。分数与推荐来自原冻结表，未使用本轮policy标签更新。

## 逐政策最坏集合与实际服务间距

|policy|worst set|worst Q|前两名margin|next distinct margin|
|---|---|---:|---:|---:|
|K215_C|["R1_S75_D7_ABRUPT"]|26042|474|474|
|K215_T|["R1_S75_D7_ABRUPT"]|25952|474|474|
|K215_O|["R1_S75_D7_ABRUPT"]|25932|474|474|
|K215_CT|["R1_S75_D7_ABRUPT"]|25996|474|474|
|K215_CO|["R1_S75_D7_ABRUPT"]|25986|474|474|
|K215_TO|["R1_S75_D7_ABRUPT"]|25941|474|474|
|K215_CTO|["R1_S75_D7_ABRUPT"]|25974|474|474|
|K644_C|["R1_S75_D7_ABRUPT"]|26652|474|474|

## 比较口径和证据边界

policy_pair_diagnostics.csv同时提供完整六风险及S25/S75三族子目录的tau-b、strict reversal与tie transitions。两侧均严格场景对作为逆序率分母，分母0为NULL；tau未定义为NULL。真实最坏并列全部保留，不按名称拆分。rank_reversal_evidence.csv列出每次变化对应的四个精确Q；worst_set_switch_evidence.csv保留所有集合变更及是否互斥。

同预算比较按same_K筛选，单/双/三位置用support_count_a/b分组。每对投资额同时保留；资本取整带来投资差，不能称严格等投入因果实验。risk_parameter_effects.csv比较同policy的两个严重度；severity相同比例不等于跨资源同物理损失。policy是复用比较单位，98个cell不能作为98个独立实验。

L2/L3零损失比例见上表，mixed-policy变化见逐政策worst set及same_K pair。是否需要configuration-aware排序必须同时考虑严格翻转、互斥worst switch与非零Catalog regret；不事后设置强/弱阈值，不将并列集合扩大视为严格排序翻转。

科研决策：INCOMPLETE_PILOT_NO_TRAINING_PENDING_INFRASTRUCTURE_REVIEW。若只出现tie transition或Catalog regret始终0，则没有本pilot中替代静态推荐的目标差证据；若存在严格翻转/非零regret，则只支持本固定网络和有限目录中的描述性配置依赖，不能推断ML必然有增量或跨网络泛化。

## 执行、资源及身份链

91次新增累计solver时间=70.147999秒；已记录worker墙钟之和（缺失38格，未填零）=800.684秒；本次88格执行墙钟=828.531秒；采样最大worker RSS=311742464 bytes。原TimeLimit180秒、Threads1、SoftMemLimit3 GB、MemLimit4 GB及全部容差未改变。Gurobi环境内存限制不是Python进程绝对内存保证，RSS也是采样值。

原10013失败记录、旧runner及修复身份保留；本次RSS采样进程退出事件已从既有精确packet恢复（零重算），随后WinError 5发生在phase=SOLVING写入、optimize之前，按系统异常停止，未修改runner或参数。55个优化意图中实际仅54次optimize，最后失败格不能凭意图文件计成已求解；前三格与本次88格位于同修复状态目录，旧10格不重复求解。mutable进度及授权指针的旧版本在continuation中另存快照；旧报告的历史manifest仍保留，不静默重写。完整日志、MPS、primal、matrix、checkpoint SHA和冻结源码链可追溯。

执行授权已撤销；暂存目录剩余文件=0。ML_FITS=0、FORMAL_CCG_MODIFICATIONS=0、EXISTING_V1_MODIFICATIONS=0。不自动训练或合并PR；任何离线排序变化都不是C&CG端到端加速证据。

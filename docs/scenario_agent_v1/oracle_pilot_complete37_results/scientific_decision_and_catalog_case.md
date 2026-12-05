# 完整pilot科研决策与专项比较

ORACLE_PILOT_EXECUTION: COMPLETE。EXACT_MATRIX_CERTIFICATION: PASS。98/98格（7历史认证+91新增精确认证）；已有61格checkpoint SHA未变，已认证格重复优化0，标签冲突0，缺失或未认证0。当前授权已撤销，ML_FITS=0，正式C&CG及既有V1修改0，不自动合并PR。

## 主要冻结结论

14个政策的真实最坏集合均仅含R1_S75_D7_ABRUPT，worst-set diversity=1；最坏Q与第二危险Q之差均474 vehicle，next-distinct margin同样474。

全六风险目录：同预算42个policy pair、跨预算49个policy pair，严格排序翻转、并列转换、最坏集合变更及互斥最坏切换均为0；tau-b全部为1。S25/S75子目录也按冻结规则独立报告，见comparison_summary.csv。真实中间排序中的并列保留，未用名称拆分。

L1风险激活28/28=100%，损失237或711 vehicle；L2激活14/28=50%，另14格零损失，损失范围0–237；L3激活14/28=50%，另14格零损失，范围0–217。损失均为同政策精确NR减精确风险Q，未使用28000-Q替代中断损失。

## Mixed政策与配置效应

固定K215，七种support的六风险损失向量完全一致。固定K644，除R3_S75外其余风险损失亦一致；R3_S75损失C-only=217，T-only、O-only及CT/CO/TO/CTO均=16。由此可观察到201辆的配置相关损失幅度差异，但没有风险相对排序变化；Mixed没有表现出超出单独T/O的额外损失改善。各政策投资额因整数取整不完全相等，不能把这些描述性对照称为严格等投入因果效应或混合协同效应。

Q随policy变化不等于排序随policy变化。C-only的基准服务量及最坏Q仍可能高于T/O；中断损失更小也不自动意味着更好的鲁棒服务目标。完整Q表与中心化损失对照分别保存，不混淆政策质量与Scenario Agent排序任务。

## Catalog regret 474案例

对应policy=K644_C=(915,0,0)。冻结Catalog推荐R1_S25_D7_ABRUPT，精确Q=27126；真实最坏R1_S75_D7_ABRUPT，精确Q=26652；regret=474 vehicle。所有14政策这两个场景均保持S75严格更危险，差均474，没有policy导致的反转，也不是真实最坏并列。

原因可追溯到原冻结历史池：排除目标政策全部标签后，仅有其他政策(713,135,6)的R3_S75同RHS精确历史值27286。五个风险没有同RHS历史值，按预注册规则回退到27286；唯一有值的风险也为27286，六个预测分数全部并列。冻结RHS哈希排序选了R1_S25。这是稀疏历史覆盖与预测并列回退的错误，不是当前精确数据证明的配置依赖。没有重算或改写冻结Catalog，也不能由这个错误直接认定ML具有增量价值。

冻结Catalog命中13/14，13个regret=0，唯一474；均值33.857142857 vehicle，最大474。不能用事后观察到的共同最坏场景替换原推荐，再作为预先可部署基线评分。

## 科研决策与边界

AGENT_V1_1_RESEARCH_DECISION: NO_GO_RETRAINING_FOR_POLICY_AWARE_RANKING_ON_THIS_PILOT。

完整实验支持部分配置影响中断损失幅度，但不支持在当前14-policy/7-RHS范围内需要policy-aware场景排序：全部风险排序保持一致。Catalog一次非零regret只证明该历史预测基线有错误，不证明政策依赖或ML增量。故本数据不作为继续训练配置感知排序Agent的正向证据，先保留完整结果供独立验收。

该结论仅针对固定V3网络、两个预算、冻结onset/duration/recovery和六风险+NR目录。不能外推为任何政策、任何风险机制均不可能翻转，也不声称跨网络泛化。若未来扩展，应另行预注册独立科学问题；不向本轮追加场景制造翻转。不训练Agent，不把离线诊断称为C&CG端到端提速。

## 执行身份与资源

实际使用验收命令authorize --pending-only和resume，先执行旧失败查询的新002 attempt，再执行其余36格。原001 attempt、10013/WinError 5记录、旧runner及全部授权身份链均保留。37次新增优化没有重算原61格。

部分worker正常退出后的父进程RSS采样仍出现NoSuchProcess；只接收已经落盘并通过原完整整数证书验证的packet，最后使用相同resume命令完成checkpoint更新，无额外优化预算。原始父进程异常、实际OPTIMAL日志及恢复事件均保留。相关worker墙钟/RSS未测得字段保留NULL，不填零；实际Gurobi runtime仍有记录。

180秒、单worker、Threads1、3 GB软/4 GB硬Gurobi环境内存限制与数值容差全部未变；Gurobi环境限制不是Python进程绝对内存保证。所有日志与MPS归档后核对SHA并删除对应ASCII暂存源，最终D:/gurobi_pilot_logs/为空。有限退避只重试文件原子替换，不重新调用optimize。

# B1-P1 Gate 1有限数值认证报告

日期：2026-12-04（Asia/Shanghai）。最终结论：**PASS_GATE_1**。

仅代表冻结12个合成核心实例在本协议范围内通过；10例可行词典序最优，2例预先设计为不可行的负例正确判为不可行。不是12个可行最优，不是完整35例、精确Q专项、真实汽车案例或理论原创性认证。

## 授权与身份

先完成针对性独立复审：208项检查通过、失败0、跳过0；35例独立有限枚举重跑一致；原193清单及整改71项SHA复核；原213行中Gate 1的44个目标、锁定、输入和预期逐一比对。20,884项历史保护SHA在执行前后均全部匹配。原193活动源码中此前授权修改的5项通过原字节备份核对，不谎称193项原位均未改。

分支`v2.5-phase1-numerical-certification`，HEAD `02143f46cab6e6a173a0f495e21b20d21311096f`；既有未提交成果保留，完整工作区开始/结束见workspace_before.txt、workspace_after.txt。数学规格仍B1R.01–39；实现修订B1-P1-R1、schema B1-P1-0.1；代码SHA `aa447dd8718ad9265c78db18426129c7d45bbb075502b2f3820e027dd6faffe0`，协议SHA `adffa8d393783ae72880ec55306fb260c3027b73e02f54395e154ba182aa1dbd`。本轮没有修改模型/原型代码、实例、答案、风险或冻结协议。

用户条件性授权仅在复审通过后发出，绑定代码、协议、每实例配置、任务清单、44上限及运行路径。原false授权文件未改；本轮独立活动记录gate1_authorization_record.json执行结束已false，issued快照及closure记录保留。现有控制器完成44个有序槽，余量0，重复/其他阶段无可用额度。没有自动Gate 2或补算。

## 实际执行

Gurobi13.0.1，12次显式环境启动，真实optimize44次（日志块、MPS与哈希账本三重计数一致）：42次OPTIMAL、2次预期INFEASIBLE；超时/未认证/失败0，无重试。单worker、Threads1、Seed0、单次30秒、SoftMemLimit1GB/MemLimit2GB、gap0和原数值容差保持。没有套用旧Oracle pilot的180秒或3/4GB限制。

累计solver Runtime约0.108000秒；本轮执行壁钟约18.239049秒。两个口径不同，不能将差值全部归因于某一环节，更不能据此宣称算法加速。观察到最大Gurobi环境内存0.000371704GB；Python进程峰值未测，环境内存限制不等于整个进程的绝对内存保证。

|实例|认证状态|最坏服务|标准化准备费用|调用数|
|---|---|---:|---:|---:|
|no_risk|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|1|0|3|
|multilevel|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|1|0|3|
|shared_component|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|1|0|3|
|multi_input_output|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|2|0|3|
|window_0|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|0|0|5|
|window_1|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|1|1|5|
|T1_base|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|1|4|9|
|BTO_release|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|1|0|3|
|locked_release|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|1|1|5|
|hard_storage_infeasible|ROBUST_INFEASIBLE|NULL|NULL|1|
|plan_FIXED|ROBUST_INFEASIBLE|NULL|NULL|1|
|plan_UPPER|LEXICOGRAPHIC_OPTIMAL_CERTIFIED|0|0|3|

服务和费用为冻结合成实例的单位/标准化台账口径，不是企业经济校准。上述NULL不可行值没有改成0。

## 数值与物理交叉认证

全部42个可行调用gap=0、objective与bound匹配独立预期；原始行最大违反量和物料平衡残差均0，整数残差0，独立事件重放恢复全部库存/释放状态与实际赋值一致。2个不可行记录无可行见证，残差保持NULL；Gurobi不可行判定与独立穷尽相符，未伪造不可行的原始矩阵解证书。

另用不导入SDK的独立MPS读取器检查全部44份真实逐调用MPS：变量/整数域/上下界、所有原约束、额外服务/费用/成员固定式、目标方向和系数均与冻结模型一致。不是仅凭OPTIMAL或程序能运行判通过。每调用记录见gate1_actual_call_ledger.csv；物理残差见gate1_physical_residual_audit.csv；独立答案见gate1_independent_answer_comparison.csv。

12份原始solver.log、12份基础MPS、44份逐调用MPS、原始调用JSON、层结果、模型/执行身份、结果及各任务原归档SHA全部保留。日志暂存文件在关闭后由原执行器复制、SHA验证再删除，原暂存目录均不存在。

## 科研解释和未认证范围

T1_base验证给定共享/专用准备实例的服务1、费用4、库存(C,A,B)=(1,1,0)，以及相同PRE在不同风险下的不同追索用途。T2只验证本轮齐套/共享资源基本流账；不认证整数强化改善。T3遮蔽/截断/翻转的精确Q专项仍PENDING，额外8次未授权、未执行。

全部scenario_services明确为鲁棒解已实现服务，未称为exact Q。12个输入均无fixed_terminal；公共固定参数由静态回归支持，真实成员检查只认证终端X等式，不能冒充固定所有PRE q/J/X的独立Q评价。最优集合只认证终端投影，本轮10可行例投影各1成员，不宣称准备时序唯一。详见信息结构、目标语义及接口状态报告。

B0完整可行域等价仍NOT_ESTABLISHED；真实案例数值参数BLOCK；NOVELTY_UNKNOWN；B1-R未正式冻结。ML fits0，Gate 2/T3专项/汽车优化0，没有训练或开发后悔模型/新分解算法，没有合并PR。

## 最终停止

Gate 1已完成、44槽耗尽、本轮有限授权已关闭。结果待独立人工验收，不进入下一阶段。完整最终字段在gate1_acceptance_gate.json。只读报告脚本曾出现重复字典键导致CSV组装错误，已在本轮报告脚本内修正并记录；不涉及模型/求解器/控制器，不重算任何查询，原始结果未改。

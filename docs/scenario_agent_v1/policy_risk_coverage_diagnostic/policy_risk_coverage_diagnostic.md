# 历史固定政策恢复与风险排序翻转诊断

全部产物：DIAGNOSTIC_ONLY；不是正式训练集。

- HISTORICAL_POLICY_RECOVERY: **PASS**
- EXACT_LABEL_COMPATIBILITY: **PASS**
- BATTERY_ONLY_POLICY_SENSITIVITY: **INCONCLUSIVE**
- STRICT_RANK_REVERSAL_FOUND: **YES**
- WORST_SET_SWITCH_FOUND: **YES**
- RISK_PARAMETER_COVERAGE: **INSUFFICIENT**
- INACTIVE_RISK_SCENARIOS_FOUND: **YES**
- EXISTING_LABEL_EXPANSION: **CONDITIONAL**
- NEW_ORACLE_DATA_COLLECTION: **CONDITIONAL**
- AGENT_RETRAINING: **NO_GO_PENDING_PROTOCOL**

## 恢复与兼容性

恢复420条核心+60条overlap，共480条；按design.policies声明核对20政策和分表全笛卡尔积。逐条核验budget/spend、OPTIMAL、Q=bound、gap=0、solver residual≤1e-7、exact matrix residual=0、运行分表和对应日志的最终objective/bound/gap，并核对原SHA清单。没有把LP、前缀递推或robust objective当作fixed-policy Q。

静态模型源码、原始XLSB、历史t=60状态、61–74期、零成本权重recourse、reschedule和max on-time整数目标相容；新增historical model_instance_id显式区别V1实例ID。历史求解器stage-one采用最大K的资本域，逐行政策还满足各自K预算；固定x后资本上限冗余，固定recourse Q可比，但不能混用Master状态或不同预算可行域。兼容PASS仅限此历史固定政策recourse身份核验，尚未并入V1。精确矩阵残差是历史exact_vector逐约束断言及档案值，不宣称本次重新复算了完整primal矩阵。

与V1再次交叉核验：24个历史场景的实际effective RHS均匹配；24个重叠policy/RHS的精确Q逐项一致。不存在来源相同就直接认定目标一致的推断。

## 20政策矩阵

|policy|K|Q_NR|Q_L1|Q_L2|Q_L3|Loss L1/L2/L3|worst|
|---|---:|---:|---:|---:|---:|---|---|
|K215_C|215|26753|26279|26753|26753|474/0/0|L1|
|K215_M|215|26685|26211|26685|26685|474/0/0|L1|
|K215_O|215|26643|26169|26643|26643|474/0/0|L1|
|K215_T|215|26663|26189|26663|26663|474/0/0|L1|
|K429_C|429|27057|26583|27057|27057|474/0/0|L1|
|K429_M|429|26924|26450|26924|26924|474/0/0|L1|
|K429_O|429|26838|26364|26838|26838|474/0/0|L1|
|K429_T|429|26877|26403|26877|26877|474/0/0|L1|
|K644_C|644|27363|26889|27363|27363|474/0/0|L1|
|K644_M|644|27162|26688|27162|27162|474/0/0|L1|
|K644_O|644|27033|26559|27033|27033|474/0/0|L1|
|K644_T|644|27092|26618|27092|27092|474/0/0|L1|
|K858_C|858|27667|27193|27492|27667|474/175/0|L1|
|K858_M|858|27400|26926|27400|27400|474/0/0|L1|
|K858_O|858|27228|26754|27228|27228|474/0/0|L1|
|K858_T|858|27306|26832|27306|27306|474/0/0|L1|
|K1073_C|1073|27786|27498|27492|27703|288/294/83|L2|
|K1073_M|1073|27638|27164|27638|27638|474/0/0|L1|
|K1073_O|1073|27423|26949|27423|27423|474/0/0|L1|
|K1073_T|1073|27521|27047|27521|27521|474/0/0|L1|

实际损失=同政策NR-Q；服务缺口=28000-Q，两者分别保存。所有policy/budget/spend、tie set及dense ranking signature在矩阵CSV中。

## 190组配对

|分组|policy pairs|有strict reversal的配对|strict reversals|worst变化|disjoint切换|mean tau-b|
|---|---:|---:|---:|---:|---:|---:|
|SAME_BUDGET|30|3|3|3|3|0.8816496580927725|
|SAME_CONFIGURATION_DIFFERENT_BUDGET|40|4|4|4|4|0.8945705769029125|
|MIXED_VS_SINGLE|75|5|5|5|5|0.9210997720618483|
|ALL_190|190|19|19|19|19|0.8843698515264862|

分组可重叠，不能将分组计数相加当独立样本。配对p/q方向按矩阵顺序固定，tie-to-strict与strict-to-tie随方向明确记录；strict inverse定义为两个Q差乘积<0。逆序率仅用两边都严格的场景对为分母；分母0时为NA，tau-b未定义也为NA。只有3候选，不使用Recall@3评价。无预先定义强弱阈值，因此定性敏感性标INCONCLUSIVE并报告原始数量，不能事后挑阈值支持Agent。

每个翻转和四个Q值见rank_reversal_witnesses.csv；原始日志路径可经historical_exact_label_inventory.csv连接。

首个精确见证：K215_C vs K1073_C，B_RECEIPT_1/B_PROD_4的Q分别为(26279,26753)和(27498,27492)。其余见证全部保留，没有挑选删除。

## 保护响应与风险参数

- B_RECEIPT_1：onset=66，duration=1，severity=1/2，ABRUPT；3条实际RHS变化；0/20政策服务损失为0；整个预算区间未激活配置=无。
- B_PROD_4：onset=61，duration=4，severity=1/2，ABRUPT；4条实际RHS变化；18/20政策服务损失为0；整个预算区间未激活配置=T|O|M。
- B_SHIP_4：onset=64，duration=4，severity=1/2，ABRUPT；4条实际RHS变化；19/20政策服务损失为0；整个预算区间未激活配置=T|O|M。

风险参数并不等强：L1为t66一期、L2为t61四期、L3为t64四期；severity均1/2，时间、提前期和实际可损资源不同。receipt电芯与Pack产能不能按原始单位直接加和；CSV逐行保留nominal/effective及loss。不能据此判定三个风险族的一般危险程度。

低中预算L2/L3大量Q=NR，说明在这些特定历史配置中没有服务影响；零损失不证明现实风险不重要。存量/能力余量、时点错位、BOM/运输提前期均是待验证解释，当前日志与服务汇总不能唯一归因。高C政策下L2逐步激活并出现相邻预算Q平台，L3也可激活；平台只指已观测相邻网格点，不能外推保护已经全局饱和。逐配置预算响应、同预算最大服务差异见buffer_response_diagnostic.csv；同K资本上限相同但整数spend略异，不宣称严格的等投入因果实验。

## 其他历史标签资源

{
  "phase32p_runs": 148,
  "phase32p_certificate_matched_verification_values": 378,
  "maximum_battery_profiles_on_one_identical_policy_cost_budget": 36,
  "definition_profiles": 69,
  "candidate_recovery_groups": 30,
  "warning": "Counts may repeat the same policy/RHS across optimized cases and ablations; no complete cross-case family ranking group is certified here"
}

existing_oracle_label_inventory.csv扫描全部本地V3历史阶段根CSV/JSON，并逐个检查Phase32P运行JSON。A=固定政策完整MILP表；B=C&CG历史调用；C=内生优化政策的verify/汇总；D=LP/解析/简化递推；E=定义或未认证摘要。对于C只报告solver_calls中对应verify场景的objective/bound/gap/residual匹配规模，不把投影优化/robust最优目标作为其他policy的Q。多次case/ablation可能重复，数量不能直接相加。V3.3不同目标数据未混入。32P同一预算/cost/policy的多场景覆盖仅为候选恢复线索，尚未认证跨case完整排序组。

## 六项问题与下一阶段

1. 扩到20政策后存在真实strict reversal与worst family切换，见全部原始Q见证；上一阶段5政策没有观察到不等于模型永远无配置依赖。
2. Mixed政策提供了新的配置与非零Q响应，但不能将增加政策多样性直接解释成增加rank reversal；M与Single的配对统计已单列，排序变化可能由Single高预算C端点驱动。
3. 同预算形式与同形式跨预算都可能跨过翻转点；按两个重叠分组的原始数量报告，不据非正交网格宣称某因素有更大因果作用。
4. 稳定排序部分与L2/L3未形成服务瓶颈一致，但具体吸收机制未识别；也不能排除当前三种固定时序/强度设计的作用。
5. 现有数据足够支持继续做协议和标签恢复研究，不足以直接正式重训或证明ML超越Catalog。AGENT_RETRAINING=NO_GO_PENDING_PROTOCOL。
6. 当前已有20政策含C/T/O/M，首要缺口转为风险参数的可比覆盖及跨case标签完整性；仍只有一个历史运营实例，运营环境泛化证据也缺。不能只加随机种子冒充独立环境。

建议顺序：先恢复/认证32P已有参数覆盖与同policy完整目录；再预注册验证协议和标签身份。如果仍缺覆盖，新采集仅CONDITIONAL：按已有网格的低/中/高预算及四配置固定6政策{K215_C,K644_C,K1073_C,K644_T,K644_O,K644_M}，不按模型表现选择；三风险族×onset{61,64,66}×severity{1/4,1/2,3/4}×duration{1,4,7}×ABRUPT=81单类事件，另按预定severity=1/2、onset64、duration4构造3个两族+1个三族联合，及NR，共86候选；全域失效窗口超74者事前按统一合法性规则剔除。六政策上限516次recourse。先扣除可认证历史重复，再申请求解授权。参数轴来自已存在design/grid，不据排序挑对ML有利的事件。当前不承诺GRADUAL新实验，需另行核对恢复尾窗语义；派生运营实例需有来源依据，暂不擅改库存/产能以制造翻转。

计算成本仅作规划：历史420条solver runtime中位数0.675s、P90=0.778s；516次按历史中位数线性估计5.80 solver-min，不含模型构建/验证，且更长风险可能显著更慢。沿用45秒单次上限则solver预算上限6.45小时，未实际运行。模型运行时间不能等同墙钟成本或C&CG提速。

本次Gurobi calls=0、ML fits=0、正式C&CG修改=0、既有V1修改=0。审计只恢复历史证书，不自动提交或合并PR。即使翻转存在，也不证明机器学习超过Catalog-history或在线C&CG加速。

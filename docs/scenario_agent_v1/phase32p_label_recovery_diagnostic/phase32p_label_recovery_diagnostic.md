# Phase 3.2P历史风险参数与标签恢复审计

DIAGNOSTIC_ONLY；没有拟合、求解或修改正式模型。

- PHASE32P_RECOVERY: **PASS**
- EXACT_FIXED_POLICY_LABEL_AVAILABILITY: **INSUFFICIENT**
- RISK_PARAMETER_COVERAGE: **INSUFFICIENT**
- ZERO_LOSS_MECHANISM: **PARTIAL**
- POLICY_SCENARIO_CROSS_COVERAGE: **INSUFFICIENT**
- EXISTING_LABEL_EXPANSION: **CONDITIONAL**
- NEW_ORACLE_PILOT: **RECOMMENDED**
- AGENT_RETRAINING: **NO_GO_PENDING_PROTOCOL**

## 恢复规模

{
  "run_jsons": 148,
  "raw_profiles": 69,
  "effective_rhs": 64,
  "raw_battery_profiles": 32,
  "battery_rhs": 27,
  "pure_battery_joint_profiles": 0,
  "B_calls": 378,
  "C_calls": 378,
  "exact_calls": 756,
  "unique_policy_rhs": 170,
  "duplicate_calls": 586,
  "conflicts": 0,
  "distinct_policies": 43,
  "mixed_policies": 14,
  "battery_unique_labels": 48,
  "NR_missing": 0,
  "zero_loss": 30,
  "positive_loss": 18,
  "matched_parameter_menus": 10,
  "conditional_complete_policy_menus": 11,
  "ranking_pairs": 6,
  "strict_witnesses": 0,
  "historical_complete_runtime_groups": 296,
  "missing_battery_cells": 1113,
  "pilot_policies": 14,
  "pilot_cells": 98,
  "pilot_phase32p_existing_cells": 7,
  "pilot_missing_after_phase32p_dedup": 91
}

仅B/C逐场景固定政策recourse证书进入候选索引。逐项核验JSON与log的status、objective=bound、gap=0、残差≤1e-7、75810整数变量、SHA、policy可行性和实际RHS身份；相关代码由源码和冻结清单证明使用完整整数模型，未执行求解代码。D robust objective、E投影/可行性、F简化递推/LP、G定义不转换成Q。A480条保留在上一阶段独立产物，未与本阶段样本混合。CSV汇总只作交叉来源，不重复算作新标签。

模型兼容性按固定recourse边界处理：同一原始网络、历史t60状态、61–74期、on-time整数目标、buffer保护映射及实际RHS。Master资本成本/预算/禁用buffer不进入给定x后的recourse；仍逐条保留原budget/cost/ablation。不同预算选到相同x不是独立政策。B仅保留真实迭代policy与证书引用，没有生成新Master snapshot、前轮LB、active-set特征；C无对应Master-aware快照。候选标签可供fixed-policy诊断，不自动满足Master-aware训练。

## 风险与别名

名义RHS取已审计标准网络；每一effective RHS从冻结profile读取并核验哈希、实际下降、原参数和受影响period。按实际receipt/capacity键分L1/L2/L3，扩展与混合保留清单而不进入主集。raw_profiles与effective_rhs分别统计；不同duration未触及新的receipt批次时可能别名，不把参数名当成独立冲击。累计损失按资源/SKU单位分列，不把电芯数量和Pack产能直接加总。R1/R2/R3百分比和持续期相同也不等于物理冲击等强；本阶段主要onset64，跨onset/运营环境仍不足。

## 激活与机制

|risk family|unique labels|NR missing|zero loss|positive loss|max loss|Q range|
|---|---:|---:|---:|---:|---:|---|
|L1|13|0|1|12|711|26202–27798|
|L2|18|0|15|3|458|26676–28000|
|L3|17|0|14|3|458|26676–28000|

Loss=相同recourse模型、同policy的精确NR−Q；缺少NR为NULL，不填零。需求缺口28000−Q另列。激活频率分母仅有NR匹配标签，逐参数与政策原始记录在risk_activation_summary.csv及risk_activation_by_parameter.csv；参数别名保留在parameter_aliases_json，不当独立标签重复计数。

机制证据计数：{"OBSERVED_RESCHEDULING_AND_CATCHUP_SUPPORT": 23, "INVENTORY_BALANCE_SUPPORT_ONLY": 1, "MECHANISM_UNIDENTIFIED": 6}。容量余量见证要求已认证NR流量满足每一被削减容量，且无receipt变化，因而原NR最优primal在该纯容量冲击下仍可行；此为充分的“无需改变计划即可保持服务”证据，不证明其他解释全不存在。catchup证据逐弧记录受影响时期相对NR少生产/少运输量和结束后相对NR增加的流量，二者均为正才标为观察到延期与追赶；最优排程不唯一，因此仅是支持性机制。receipt的累积库存差也仅为物料平衡支持。其余标MECHANISM_UNIDENTIFIED。未根据零损失推断真实世界风险不重要；时点错位、其他BOM瓶颈记录只能提供线索，不能唯一归因。

## 交叉覆盖与排序

{
  "(64, '1/2', 7, 0)": 4,
  "(64, '1/2', 4, 0)": 1,
  "(64, '1/4', 4, 0)": 1,
  "(64, '1/4', 7, 0)": 1,
  "(64, '1/4', 11, 0)": 1,
  "(64, '1/2', 11, 0)": 1,
  "(64, '3/4', 4, 0)": 1,
  "(64, '1/2', 7, 2)": 1
}

上述menu为定义驱动的同onset/severity/duration/recovery三族目录，complete数量是事后条件完整组，绝不等于运行时完整目录。历史Oracle/verify完整目录见historical_runtime_groups.csv；缺失格见missing_label_matrix.csv。一个固定policy在多种参数上的覆盖不等于多个policy相互覆盖。相同RHS别名与重复调用折叠后进行统计，原始调用全保留；没有冲突Q。

同参数条件配对6组，strict reversal witness=0；这些配对重用相同政策与参数菜单，不是独立实验。near-tie仅作≤1辆描述性标记，gap_p/gap_q保留实际最坏差；worst regret为用p的最坏集合在q选择风险所漏掉的Q差区间。分母无严格可比较对时逆序率为NA，tau未定义为NA。候选3个不报告Recall@3。

固定预算配对仅标明历史case共同预算域，不以不同预算重复优化出来的robust objective冒充固定政策效应。固定policy改变参数可从coverage/activation逐行对照；固定类型跨预算、Mixed vs Single的标记和配对保留，内生政策与上阶段人工固定政策不池化。现有条件配对不构成无偏政策抽样，不能直接证明ML优于Catalog。

## 六个问题与决策依据

1. 可恢复规模按B_calls/C_calls与unique_policy_rhs分别报告，不能把重复调用当独立标签。
2. 部分零损失有NR容量余量直接见证，部分仅库存支持或完全未识别，因此ZERO_LOSS_MECHANISM=PARTIAL/UNIDENTIFIED而非普遍归因。
3. 实际翻转见逐条Q证据；缺少足够配对时不从不同policy的单场景Q推导翻转，极小gap单列，不包装成管理收益。
4. 相比参数目录本身，主要缺口是policy×参数RHS的完整交叉；历史onset和运营实例也单一。SUFFICIENT要求至少覆盖预先定义的全三族参数菜单与政策交叉，不事后以某个成功菜单放宽标准。
5. 在恢复既有B/C证据后仍存在missing矩阵，新增小pilot建议仅供审查；不是宣布所有缺失都必须现在求解。
6. 先按proposed_oracle_pilot_design.md冻结规则并扣除已认证重复，再独立授权采集与协议验证。Agent继续NO_GO_PENDING_PROTOCOL。

验收：Gurobi=0，ML fits=0，正式C&CG修改=0，既有V1修改=0。受保护文件哈希保持不变，无自动PR合并。

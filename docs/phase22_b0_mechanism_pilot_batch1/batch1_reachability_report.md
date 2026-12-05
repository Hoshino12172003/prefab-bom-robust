# Batch 1 缓冲形成可达性机制结果

完成认证24/24，其中复用7，新认证17；新增optimize 210/210。既有复用任务的96次计划调用不计新增，Batch1全部任务计划调用306，保留原Pilot总上限1420。

## 实际结果

|条件|P0服务|P1服务|P1费用|
|---|---:|---:|---:|
|WINDOW_19|0|0|0|
|WINDOW_20|104|104|212|
|WINDOW_21|172|172|215|
|WINDOW_22|172|172|215|
|WINDOW_23|172|172|215|
|PRODUCTION_0|104|104|212|
|PRODUCTION_108|148|148|215|
|TRANSPORT_0|172|172|215|
|TRANSPORT_108|172|172|215|

基线为3003辆BEV、28个订单组、55条不同冻结风险轨迹；915是原保护清单记录，不是风险数量。源码/输入身份及每次实际风险列表随任务归档。沿用FROZEN_RSP_C_ZERO：普通电池库存/外部供应/历史电池流不提供正常经营信用，非电池正常状态保持；因此服务值不能直接解释为企业正常经营交付预测。原始工作簿、网络/BOM和所有既有实验保持不变。时间单位为源时期，period_days=NULL，不擅自解释为天或周。

费用为完整10/6/4组件组合参考单位，不是真实美元；配额为保护性准备专用情景资源，不是企业实际剩余能力。静态A服务172，费用215。服务不同的两个模型，费用不能用于经济效率优劣比较。

## 研究问题

RQ-M1.1：在完整组件、正预算和Q配额条件下，Cell最早20、T1 Pack最早21、OEM Pack最早22；20是准备入料路径、1是加工、1是T1→OEM运输。实际数量还受S、C、F和B约束，W22不代表任意数量OEM Pack可达。W23对本组无逐期速率、零暴露费实例不会自动增加终端数量可行域。

RQ-M1.2：逐项服务差见static_A_vs_B0_results.csv；A为同预算/增量费用/风险后追索/ALL55的形成约束松弛。是否高估由非负差值决定，不用相同服务推断可行域相同。

RQ-M1.3/1.4：在W22全部位置均有路径时，准备生产配额变化仍产生服务差；因此观察差异并非仅最短路径边界。详见PRODUCTION行。运输配额的效果按实际结果独立报告，不预设其有效。

RQ-M1.5：当前Q总配额、无逐期速率/机会日历/非零时间成本条件下，P0与P1值及边际范围按9对逐项核验，P0的独立认证器实际重构完整JIT轨迹；有限一致不证明一般定理，也不证明非单点联合集合或完整时间轨迹集合相同。

RQ-M1.6：形成约束与是否采用完整P1时间状态是两个问题。已认证可达性差支持保留B0形成约束作为主模型候选；但九组结果未提供P1相对P0的额外机制收益证据，不能据此宣称完整时间状态必不可少。19项合成、11项锚点和30次补充认证仍只支持对应已冻结范围，真实企业校准和论文正式评价未解锁。

## 风险、最优集合及性能边界

risk_activation_diagnostic.csv仅记录secondary_cost返回见证。每行含正常/受扰容量、流量/松弛、各组件库存、T1/OEM Pack库存、累计放行及订单交期。初始/新增库存不重复记账。库存来源混合，未追加FIFO来源分解或短缺因果求解；零库存不自动证明物料短缺，容量紧性不证明风险因果损失。每风险的服务是可行见证值，不是各自独立最优Q。L2/L3延续补充阶段机制激活PARTIAL结论，不能通过本轮某个紧约束升级为因果覆盖PASS。

最优范围在服务和费用固定后完成。Cell分量按10/6/4展开，不能简单相加。若三坐标界均为单点，可认证终端投影为单点；否则仅边际范围，不把笛卡尔积当联合集；不宣称完整准备轨迹唯一。没有联合枚举。

阶段计时存在包含关系，不能相加。导出、序列化、checkpoint和监控未独立分离的值保留NULL，原有逐阶段归档策略未变。树RSS为执行段采样值，不是全流程精确峰值；Gurobi内存限制不保证Python树上限。本轮端到端计时与历史NR回放26.83倍无直接可比性，不构成算法加速证据。

## 最终状态

```json
{
  "BASELINE_INTEGRITY": "PASS",
  "BATCH1_TASK_COMPLETENESS": "24/24",
  "EXACT_SERVICE_CERTIFICATION": "PASS",
  "EXACT_COST_CERTIFICATION": "PASS",
  "INDEPENDENT_WITNESS_VALIDITY": "PASS_CERTIFIED_RECORDS",
  "HISTORICAL_RESULT_REUSE_VALIDITY": "PASS_7_EXACT_MODEL_CONTEXT_TASK_IDENTITIES",
  "STATIC_A_B0_RELAXATION_VALIDITY": "PASS",
  "PREPARATION_WINDOW_MECHANISM": "SEE_CERTIFIED_WINDOW_ROWS",
  "PREPARATION_RESOURCE_MECHANISM": "SERVICE_EFFECT_OBSERVED",
  "NONTRIVIAL_REACHABILITY_EFFECT": "BEYOND_PATH_BOUNDARY_RESOURCE_EFFECT",
  "P0_P1_EQUIVALENCE_EVIDENCE": "PASS_9_CONDITIONAL_PAIRS_VALUES_AND_MARGINAL_RANGES",
  "B0_MODEL_NECESSITY_EVIDENCE": "FORMATION_CONSTRAINTS_SUPPORTED_AS_CANDIDATE;P1_SUPERIORITY_OVER_P0_NOT_DEMONSTRATED",
  "L1_ACTIVATION_COVERAGE": "CUMULATIVE_RELEASE_WITNESS_DIAGNOSTICS;NO_NEW_CAUSAL_COUNTERFACTUAL",
  "L2_ACTIVATION_COVERAGE": "CHANGED_CAPACITY_BINDINGS_17;CAUSAL_SERVICE_LOSS_UNCERTIFIED",
  "L3_ACTIVATION_COVERAGE": "CHANGED_CAPACITY_BINDINGS_43;CAUSAL_SERVICE_LOSS_UNCERTIFIED",
  "END_TO_END_EXECUTION_FEASIBILITY": "PASS_BATCH1_ONLY",
  "BATCH2_READINESS": "CONDITIONAL_INDEPENDENT_REVIEW_AND_EXPLICIT_AUTHORIZATION",
  "REAL_CASE_ECONOMIC_CALIBRATION": "BLOCK",
  "REAL_CASE_OPERATIONAL_CALIBRATION": "BLOCK",
  "FORMAL_PAPER_EXPERIMENT_READINESS": "BLOCK",
  "FORMAL_SOLVER_EXECUTION_AUTHORIZED": false,
  "new_calls": 210,
  "reused": 7,
  "new_certified": 17,
  "certification_failures": 0,
  "execution_error": null,
  "total_wall_seconds": 3146.64069140004,
  "execution_wall_seconds": 3081.4880854999647,
  "new_solver_Runtime": 107.65600109100342,
  "peak_execution_tree_RSS_bytes": 1336594432,
  "ML_fits": 0,
  "CCG_modifications": 0,
  "formal_model_modifications": 0,
  "joint_enumeration_calls": 0,
  "protected_files_verified": 18447,
  "protected_hash_changes": 0,
  "environment_optimize_calls": 0,
  "resource_exceptions": 0
}
```

限定授权已关闭；Batch2未启动。停止等待独立审阅。

## 具体边界与负结果

W20的认证终端状态为(212,0,0)，只形成Cell；W21至W23为(0,172,0)。W22且C_pre=108时为(80,108,0)，服务148，与同服务目标口径的静态A差24。所有这些向量均由R1坐标上下界相同认证，不只是采用某个代表解。

F_pre=0、108、215三档的服务均为172，终端均为(0,172,0)，本组未观察到准备运输配额的增量服务价值；全部M1最优终端OEM Pack为0。这不证明其他成本、风险集合或参数下OEM位置无价值，也没有据此改变冻结风险。

总墙钟字段为执行器从启动预检至最终执行证据写入的计时，另列正式执行段墙钟；不包含报告分析生成及最后文件清单复核，不能把该边界外工作伪装为已分离计时。

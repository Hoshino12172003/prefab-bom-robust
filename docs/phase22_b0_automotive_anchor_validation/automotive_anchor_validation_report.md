# 汽车锚点精确求解验证

实际完成且认证11/11，失败/未认证0，未执行0。真实optimize调用111/111，环境预检0次optimize（仅初始化环境核验license，未创建测试MILP）。

本轮基线264项测试重新通过；正式实例3003BEV/28组、55风险轨迹。915是清单记录。17,638原保护文件加汽车后端包共17676份既有文件哈希未变，配置/后端/认证器/锚点身份未变。

按本轮优先级，第一批先执行原新追索对照的既有来源OPT_014，再EVAL_166和原方程辅助控制；这是依赖排序，不是增加或更改任务。其余批次只有前批全部通过才进入。源全部PRE、预算/成本/风险/数值标准和30秒/1GB软/2GB硬内存均未调整。

状态与未执行原因逐项见anchor_task_execution_results.csv。实际各层状态、界、格点、精确成本、独立见证和NodeCount分别见对应CSV。原新固定政策NR最优服务值相同；该结论仅限授权NR实际对照，不冒称L1/L2/L3均另做原新成对数值求解。

同账A/B0与适用P0/P1关系在本锚点通过；边际范围不等于完整联合集，代表政策不同不当作等价失败。

执行输出在独立run目录，保留checkpoint、逐阶段原始列gzip、MPS gzip、输入规格/别名/上下文、证书及日志。artifact哈希逐一核验。进程树内存和Python函数计时为观测值，包含监控/写入开销；缺失的细分计时保留NULL，不能用总wall代替solver Runtime。

执行异常：无

限定授权已关闭，正式求解授权始终FALSE。未启动完整66优化/220评价、未执行未授权集合枚举，未改旧模型/风险/CCG，ML0；真实企业经济/运营校准和正式论文实验仍BLOCK。不自动合并PR，停止等待人工审阅。

## 逐项结果

|任务|状态|精确服务值|标准化准备费用|optimize次数|
|---|---|---:|---:|---:|
|OPT_001|CERTIFIED|215|215|12|
|OPT_002|CERTIFIED|215|215|12|
|OPT_003|CERTIFIED|215|215|12|
|OPT_004|CERTIFIED|215|215|12|
|OPT_025|CERTIFIED|0|0|12|
|OPT_006|CERTIFIED|172|215|18|
|OPT_007|CERTIFIED|0|0|12|
|OPT_014|CERTIFIED|172|215|18|
|EVAL_166|CERTIFIED|172|N/A 固定政策评价|1|
|EVAL_167|CERTIFIED|172|N/A 固定政策评价|1|
|LEGACY_NR_FIXED_CROSSCHECK|CERTIFIED|172|N/A 固定政策评价|1|

费用单位为完整10/6/4组件组合的参考准备费用，不是真实货币。固定评价费用不作为该评价的优化目标，来源政策费用另见fixed_policy_anchor_results.csv。

## 计算及证据验收

总墙钟19768.262秒；所有原生solver Runtime合计46.998秒。独立见证函数观测计时5608.830秒；阶段原始导出写入函数2299.368秒。这些Python计时含本轮sys.setprofile观测器开销，不能据此估计关闭观测器后的运行时间，也不能归因于Gurobi内部求解慢。函数计时存在包含关系，禁止机械相加。

进程树采样峰值1236791296字节；最低系统可用内存10191503360字节；资源异常0。最终核验499个checkpoint登记的不同归档文件；17676份受保护既有文件全部哈希保持不变。ASCII暂存目录的文件已由冻结runner归档，正式原始证据见experiments/b0_mechanism_anchor_runs/anchor_20261201_181729。

## 最终判定

|字段|状态|
|---|---|
|BASELINE_INTEGRITY|PASS|
|ENVIRONMENT_PREFLIGHT|PASS|
|ORIGINAL_RECOURSE_SOLVER_CROSSCHECK|PASS_NR_FIXED_POLICY_ONLY|
|AUTOMOTIVE_DIRECT_MILP_EXECUTION|PASS|
|EXACT_SERVICE_CERTIFICATION|PASS_ALL_ANCHORS|
|EXACT_COST_CERTIFICATION|PASS_ALL_OPTIMIZATION_ANCHORS|
|INDEPENDENT_WITNESS_VALIDITY|PASS_CERTIFIED_STAGES|
|OPTIMAL_RANGE_CERTIFICATION|PASS_COMPLETED_TASKS|
|STATIC_A_B0_ANCHOR_VALIDATION|PASS|
|P0_P1_ANCHOR_VALIDATION|PASS_SCOPED_NR_ANCHOR|
|FIXED_POLICY_EVALUATION_VALIDITY|PASS|
|RESOURCE_CONTROL_VALIDITY|PASS_LIMITS_ENFORCED|
|CHECKPOINT_INTEGRITY|PASS_EXISTING_CHECKPOINT_AND_ARTIFACT_HASHES|
|ANCHOR_TASK_COMPLETENESS|11/11|
|COMPUTATIONAL_BOTTLENECK|OBSERVED_PYTHON_CERTIFICATION_EXPORT_AND_PROFILER_OVERHEAD_DOMINATE_NATIVE_RUNTIME|
|FULL_MECHANISM_PILOT_EXECUTION_READINESS|CONDITIONAL_SEPARATE_PROTOCOL_REVIEW_AND_AUTHORIZATION|
|REAL_CASE_ECONOMIC_CALIBRATION|BLOCK|
|REAL_CASE_OPERATIONAL_CALIBRATION|BLOCK|
|FORMAL_PAPER_EXPERIMENT_READINESS|BLOCK|
|FORMAL_SOLVER_EXECUTION_AUTHORIZED|FALSE|
|HEAD|02143f46cab6e6a173a0f495e21b20d21311096f|


run_sha256_manifest.json保留冻结queue关闭时的历史快照；限定授权最终关闭及history追加后的完整字节身份另存final_run_sha256_manifest.json和本目录sha256_manifest.csv，不覆盖原快照。

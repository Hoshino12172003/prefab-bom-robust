# Oracle Pilot 独立执行前验收

状态：**READY_FOR_EXPLICIT_USER_AUTHORIZATION**。审查独立读取冻结产物，未重新生成或修订协议。

|检查|结果|
|---|---|
|FROZEN_PROTOCOL_INTEGRITY|PASS|
|POLICY_RISK_IDENTITY|PASS|
|HISTORICAL_REUSE_CERTIFICATION|PASS|
|QUERY_MATRIX_COMPLETENESS|PASS|
|RUNNER_AUTHORIZATION_GATE|PASS|
|CHECKPOINT_RESUME|PASS|
|RESOURCE_PREFLIGHT|PASS|
|INDEPENDENT_PREFLIGHT|PASS|
|EXECUTION_AUTHORIZED|False|
|GUROBI_CALLS|0|
|ML_FITS|0|

## 冻结身份与计划

协议：`oracle-pilot-v11-eef599b1f6e4bdc64cbc001771488552022083c7c1d266cf1d96b71e83b54894`；模型：`v3-fixed-recourse-5b01cb68dd1260dfb568319c407b9a17ff5a4b91cef52d848f83db5257098dfd`；目标：`V3_on_time_count`。

逐项核验冻结manifest及2806个来源文件SHA，重建XLSB/代码/t60/61–74期/目标函数的实例身份；168个既有V1、协议和模型文件在审查前后哈希未变。

14政策 × 7独立有效RHS = 98格，无缺失/重复；7格沿用同实例精确历史认证，79风险+12 NR = 91次待求解。14政策各有唯一NR槽，2个已有同实例认证、12个计划新增；这表示计划覆盖，不表示12个新NR已经求出。

6格旧NR来自不同Phase31R实例，禁止复用，Q_reused为空，执行处置NEW_EXACT_SOLVE。K644_C/K644_T另有被拒绝的旧实例候选，但已有同实例Phase32P证书，仍只复用后者。

预算用Fraction核验；独立按两个预算和七种support资本等分/向下取整重建14政策，不按Q筛选。风险由原始事件重算整数receipt/capacity变化、实际受影响时期及nominal/disrupted值，7个RHS不等价重复；NR加L1/L2/L3各25%/75%、onset64/duration7/ABRUPT。没有根据激活或翻转结果增删场景。

## 历史认证复用

|policy|scenario|精确Q|原始JSON指针|
|---|---|---:|---|
|K644_C|NR|27363|artifacts/v3_phase32p_20261111_224834/runs/GAMMA_2.json/solver_calls/1|
|K644_C|R1_S25_D7_ABRUPT|27126|artifacts/v3_phase32p_20261111_224834/runs/R1_S25_D4_ABRUPT_B100.json/solver_calls/2|
|K644_C|R1_S75_D7_ABRUPT|26652|artifacts/v3_phase32p_20261111_224834/runs/R1_S75_D4_ABRUPT_B100.json/solver_calls/2|
|K644_C|R2_S25_D7_ABRUPT|27363|artifacts/v3_phase32p_20261111_224834/runs/R2_S25_D7_ABRUPT_B100.json/solver_calls/2|
|K644_C|R2_S75_D7_ABRUPT|27126|artifacts/v3_phase32p_20261111_224834/runs/R2_S75_D7_ABRUPT_B100.json/solver_calls/2|
|K644_C|R3_S25_D7_ABRUPT|27363|artifacts/v3_phase32p_20261111_224834/runs/R3_S25_D7_ABRUPT_B100.json/solver_calls/2|
|K644_T|NR|27092|artifacts/v3_phase32p_20261111_224834/runs/R1_S50_D7_ABRUPT_B100__NO_C.json/solver_calls/1|

证书复核：原始调用OPTIMAL、75810整数变量、objective=bound、gap=0、residual≤1e-7，实际solver log同值；从原始迭代/verify政策和事件重新匹配固定policy/RHS。沿用已冻结的历史认证，不伪造新的primal、runtime或新求解器调用。

## 独立runner与硬门

`scripts/run_scenario_agent_oracle_pilot.py`为PowerShell可调用入口；`src/scenario_agent/oracle_pilot/`隔离协议检查、调度、worker及整数见证验证。冻结清单是唯一query来源。原授权文件保持false；未来显式授权追加到独立执行目录，并绑定协议、runner、测试、命令入口的SHA。父进程调度前和每格前、子worker入口和optimize前均检查；未经授权不导入Gurobi、不建Env、不启动求解。

未来worker只调用既有add_recourse_block/on_time，fixed policy为数值，不调用build_master/add_stage_one/C&CG。检查模型75810 general integer变量、无binary；保存完整MPS、稀疏A、RHS/sense/bounds/objective、原始和取整primal、参数、求解日志、SHA和身份。OPTIMAL且目标/界完全一致、gap=0、原浮点残差≤1e-7、全部整数行精确满足且整数目标一致才接受。

intent先原子写入；每次attempt独立UUID目录，结果和checkpoint用fsync+replace。完整有效checkpoint跳过；已认证的孤立worker packet可提升为checkpoint；破损checkpoint阻断，不重算掩盖。失败、中断和非OPTIMAL保留，精确Q为NULL，默认不自动重试；后续额外尝试须显式追加授权。目录使用经全98格碰撞检查的16位哈希后缀，记录内部保留完整query ID以控制Windows路径长度。

## 静态与mock测试

24 tests，failures=0、errors=0、skipped=0。详见runner_test_results.txt；测试禁止导入gurobipy/sklearn。

覆盖false授权、冻结哈希变化、重复query、checkpoint跳过/损坏、TIME_LIMIT/MEM_LIMIT/OUT_OF_MEMORY/SUBOPTIMAL、objective/bound不一致、残差/版本/实例不符、Ctrl+C恢复、显式重试、孤立认证结果恢复、历史复用0求解、RAM/RSS/总墙钟保护及实时runner绑定变化。实际PowerShell命令授权正向测试仅在临时目录；真实run/resume拒绝路径及dry-run经过测试。

## 资源语义及限制

只读安装元数据确认Gurobi 13.0.1；没有启动license。瞬时可用RAM=16.469 GB，磁盘=207.130 GB；启动每个worker重查≥8 GB RAM和≥10 GB磁盘。

每次180秒solver TimeLimit；单worker/Threads1，SoftMemLimit=3、MemLimit=4，单位十进制GB，作用于Gurobi环境分配内存，并非整个Python/OS进程绝对上限。软限制可能在检查间隔超出；硬限制可能抛OUT_OF_MEMORY且没有可提取解。另由父进程约0.25秒检查6 GB RSS，仍不是绝对峰值保证；单次构建+认证等非solver时间60秒，总墙钟240秒。保护触发不提高任何冻结限额。

91×180秒=4.55 solver小时；单次额外墙钟预算60秒，91×240秒=6.07小时上界。历史耗时仅为估算参考，不保证本pilot耗时/内存。未实际构建或求解模型，真正的license、运行时模型结构和数值证书仅能在未来授权后验证，不把mock通过当作91格标签认证。

## 结束状态

**READY_FOR_EXPLICIT_USER_AUTHORIZATION**。GUROBI_CALLS=0，ML_FITS=0；真实执行目录未创建，原execution_authorized=false，未执行91次求解、未改正式C&CG、未合并PR。具体后续命令见execution_commands.md。

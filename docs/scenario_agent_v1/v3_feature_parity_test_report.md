# V3 特征一致性测试报告

日期：2026-11-23。测试文件：`tests/test_scenario_agent_v3.py`。原始机器结果：`experiments/scenario_agent_v1/test_results_v3.xml`。

最终结果：**18 passed，0 failed，0 skipped**，用时26.92秒。运行时未导入或运行Gurobi优化、未训练机器学习估计器；隔离子进程显式阻止gurobipy/sklearn导入，并完成加载及特征提取。

## 1. 用户要求的12类检查

| 要求 | 实际检查/测试名 | 结果 |
|---|---|---|
| 1 网络/BOM数量 | test_network_bom_layers；12/11/154/87059/1377/3979/40，49自身约定 | PASS |
| 2 DAG | test_manufacturing_dag_and_bad_cycle；真实图通过，人工A→B→A必须拒绝 | PASS |
| 3 原始哈希 | load_v3真实ZIP/XLSB及15个固定来源核验；25 JSON对原清单；test_source_hash_rejects_corruption | PASS |
| 4 单位/转换 | test_units_and_exact_budget；10/6/4、余款3/19、4735电芯到货；错预算单位拒绝 | PASS |
| 5 历史关联 | test_historical_join_and_sources、test_previous_lb_only；576/33/148/25及322/254 | PASS |
| 6 训练/预测同输入 | test_history_online_parity_all_fields；全部576条从导出CSV重建前状态，再调用同一extract，逐字段完全相等 | PASS |
| 7 固定顺序 | 同上及test_feature_spec_order_types_and_golden_semantics；84唯一字段、类型/单位/公式完整 | PASS |
| 8 缺失一致性 | test_nominal_missing_and_alias_parity；两种preprocessing参数化测试；NULL及flag、fit/transform/save/load | PASS |
| 9 RHS别名 | ES/DE_ENGINE_61、GS/DE_GEAR_61的RHS及全特征一致 | PASS |
| 10 防未来泄漏 | test_leakage_closed_input_contract；拒绝目标字段，首轮拒绝已初始化LB，标签不进入输入 | PASS |
| 11 版本隔离 | test_v33_and_tampered_scenario_rejected；V3.3身份、伪造RHS、错预算拒绝 | PASS |
| 12 新Master | test_new_master_plan_shared_interface；新政策(10,5,2)通过同接口，绕过位置语义正确 | PASS |

额外检查：test_standardized_reload_feature_parity对标准层重载后代表样本逐字段核验；test_deterministic_tables_and_extract检查重复转换及重复提取确定性；test_artifact_manifest_integrity_and_no_overwrite核验输出哈希且拒绝覆盖已有目录；test_no_solver_import_in_isolated_loading验证无求解器导入。

## 2. 测试运行方式

```powershell
python -B -m pytest -p no:cacheprovider -q tests/test_scenario_agent_v3.py --basetemp=experiments/scenario_agent_v1/test_tmp_v3_02 --junitxml=experiments/scenario_agent_v1/test_results_v3.xml
```

复跑时为basetemp选择新的临时目录，避免覆盖已有内容。本机默认Windows pytest临时目录无访问权限；第一次运行11通过、5项因临时目录setup失败，未发现数据/配方冲突。改用新建任务临时目录后16项通过；补充标准层重载和确定性测试后，最终18项全部通过。

没有运行旧正式优化测试或整套会调用求解器的回归；本次未改正式算法，因此测试范围限于新增数据/提取基础设施。所有新Python文件通过AST解析；正式数据输出及实现代码摘要另行逐项复核通过。

## 3. 验收边界

本报告证明数据身份、关联、时间可用性和历史/未来接口特征一致，不证明ML排序精度、算法提速、跨网络泛化或最优查询策略。预处理仅测试生命周期，交付正式数据层没有拟合参数。下一步可以冻结切分后构建训练矩阵；本次没有构建最终X/y或训练模型。

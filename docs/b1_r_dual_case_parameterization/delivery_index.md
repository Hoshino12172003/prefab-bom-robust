# 双案例参数建设交付索引

先读 [静态验收与八项回答](parameter_validation_report.md)、[机器准入门槛](case_readiness_gate.json)。

| 指定交付 | 用途 |
|---|---|
| dual_case_research_design.md | 两案例研究问题、比较方案、声明边界 |
| automotive_data_inventory.csv | 原件12表、字段、身份与许可 |
| automotive_parameter_evidence.csv | A的14个主题来源与适用性证据 |
| automotive_unresolved_parameters.csv | NULL与CONDITIONAL映射缺口 |
| parameterized_bom_evidence.csv | B所有数值叶的逐指针来源 |
| parameterized_bom_derivation.csv | 依设计输入计算的D项 |
| literature_parameter_extraction.csv | 5份全文方法审查与5篇BLOCK |
| economic_parameter_design.md | 增量费用及预算核算 |
| risk_parameter_design.md | S/P/D日历及整数别名 |
| parameterized_case_dual_product.json | 双产品单位BOM完整候选 |
| parameterized_case_multilevel.json | 双产品多层非单位BOM完整候选 |
| parameterized_case_three_product.json | 三产品共享组件完整候选 |
| automotive_candidate_manifest.json | A原始数据快照与显式NULL清单 |
| parameter_validation_report.md | 静态验证、全部验收字段及八项回答 |
| case_readiness_gate.json | 合并P0后的候选与执行状态 |
| delivery_index.md | 本索引 |
| sha256_manifest.csv | 交付文件SHA256，清单自身除外 |

补充：data_version_and_source_resolution.md区分28000订单、294/2058能力与论文70/490示例；parameter_dictionary.md给出物理单位、设计依据与敏感性；candidate_parameter_grid.json为未观察求解结果时建立的候选网格；automotive_design_options.json将设计选项和真实缺口分开。

evidence保存完整原始12表快照（CC BY4.0署名）、114族原P0登记、逐笔历史推导、能力原行定位、14项搜索记录、所有数值检查、给定日程证书及风险别名。原件不在Git内重写；本目录快照独立保存。

复现顺序，均无求解器：

1. `python -B docs/b1_r_dual_case_parameterization/intake.py`（需pyxlsb及原XLSB；脚本核对固定SHA）。
2. `python -B docs/b1_r_dual_case_parameterization/generate.py`。
3. `python -B docs/b1_r_dual_case_parameterization/evidence_register.py`（需所登记本地论文缓存以复核SHA）。
4. `python -B docs/b1_r_dual_case_parameterization/validate.py`（含原本地历史清单保护）。
5. `python -B docs/b1_r_dual_case_parameterization/finalize.py`。
6. `python -B docs/b1_r_dual_case_parameterization/verify_delivery.py`（只读交付与内容哈希检查）。

独立分支codex/b1-r-dual-case-parameterization-20261206，基于P0提交70691e290ba75e713c73567899843f57d62a65b4。仅本目录新增文件；没有P0或冻结核心修改。最终创建独立Draft PR等待人工审阅，不合并。原P0优先权缺口保留，当前EXECUTION_AUTHORIZED=false。

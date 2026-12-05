# 综合研究交付索引

优先阅读integrated_research_report.md及integrated_research_decision.json。

1. [physical_core_independent_acceptance.md](physical_core_independent_acceptance.md)
2. [scoped_physical_core_freeze.md](scoped_physical_core_freeze.md)
3. [frozen_physical_core_identity.json](frozen_physical_core_identity.json)
4. [decision_flexibility_formulation.md](decision_flexibility_formulation.md)
5. [t1_t2_t3_theorem_audit.md](t1_t2_t3_theorem_audit.md)
6. [regret_decision_formulation.md](regret_decision_formulation.md)
7. [candidate_theorem_proofs.md](candidate_theorem_proofs.md)
8. [counterexample_register.md](counterexample_register.md)
9. [decision_fusion_pilot_design.csv](decision_fusion_pilot_design.csv)
10. [algorithm_compatibility_audit.md](algorithm_compatibility_audit.md)
11. [complete_parameter_inventory.csv](complete_parameter_inventory.csv)
12. [parameter_evidence_register.csv](parameter_evidence_register.csv)
13. [source_document_register.csv](source_document_register.csv)
14. [original_case_parameter_conflicts.md](original_case_parameter_conflicts.md)
15. [economic_parameter_calibration.md](economic_parameter_calibration.md)
16. [risk_parameter_calibration.md](risk_parameter_calibration.md)
17. [preparation_capacity_calibration.md](preparation_capacity_calibration.md)
18. [real_case_parameter_candidate_config.json](real_case_parameter_candidate_config.json)
19. [parameter_sensitivity_design.csv](parameter_sensitivity_design.csv)
20. [unresolved_parameter_blockers.md](unresolved_parameter_blockers.md)
21. [parameter_source_coverage_report.md](parameter_source_coverage_report.md)
22. [literature_search_log.csv](literature_search_log.csv)
23. [core_literature_matrix.csv](core_literature_matrix.csv)
24. [closest_paper_fulltext_comparison.md](closest_paper_fulltext_comparison.md)
25. [theorem_novelty_comparison.csv](theorem_novelty_comparison.csv)
26. [contribution_boundary_audit.csv](contribution_boundary_audit.csv)
27. [research_gap_assessment.md](research_gap_assessment.md)
28. [rejected_or_downgraded_contributions.md](rejected_or_downgraded_contributions.md)
29. [proposed_paper_contributions.md](proposed_paper_contributions.md)
30. [public_budget_scope_boundary.md](public_budget_scope_boundary.md)
31. [research_history_inheritance.csv](research_history_inheritance.csv)
32. [integrated_research_decision.json](integrated_research_decision.json)
33. [integrated_research_report.md](integrated_research_report.md)

34. sha256_manifest.csv：全部本轮文件SHA，不含自身。
35. delivery_index.md：本索引。

支持证据：frozen_core_snapshot/是原核心字节副本；verification/有221调用独立读取脚本、有限枚举与24调用待审草案；evidence/parameter/有原表行级索引gzip、硬编码清单、原始官方资料及提取脚本；evidence/literature/有原始PDF、文本、元数据和检索记录。既有PDF引用原路径，无重复下载声明。

阅读范围：historical_document_catalog.json只表示3,835份历史文档身份目录，并非逐式阅读了全部历史。research_history_inheritance.csv为48条主要研究分支/子阶段继承记录，明确原结果不直接迁移为B1证据。

三个分支B_decision/C_decision/D_decision及综合机器判定互相可追溯。C分支的0表示尚无闭合的完整真实B1实例赋值；逐定义族的已校准分子没有得到独立认证，综合校准比例保持NULL，不能把整例未完成误称为139族全部没有可用数据。所有BLOCK/UNKNOWN、未取得主文和NULL均保留。

本轮没有启动Gurobi、optimize或ML，没有实施后悔优化器，没有修改历史221结果，没有正式汽车实验；执行授权false。后续候选与被冻结核心隔离，须人工审阅及另行授权。

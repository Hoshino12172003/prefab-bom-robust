# 本轮交付索引

主决策：`second_round_go_no_go.json`；综合说明：`second_round_report.md`。

参数：p0_parameter_priority_register.csv、p0_parameter_source_audit.csv、parameter_value_traceability.csv、economic_parameter_evidence.md、risk_parameter_evidence.md、original_case_data_conflict_resolution.md、p0_parameter_gate_report.md。

文献：closest_papers_fulltext_status.csv、closest_paper_equation_comparison.csv、strongest_competing_papers.md、literature_gap_closure_report.md。

理论：exact_m3_mathematical_audit.md、relaxed_m3_mathematical_audit.md、m3_counterexamples.csv、m3_positive_examples.csv、regret_decision_novelty_assessment.md。

研究决策：revised_contribution_boundary.csv、paper_structure_comparison.md、second_round_go_no_go.json、second_round_report.md。

验证与证据：verification/包含源读取、全政策与容忍度枚举、独立发运枚举、历史保护及Git原状态；evidence/保存原始数值定位和合法来源访问状态。

复核顺序（全部无求解器）：python -B verification/source_audit.py；python -B verification/enumerate_m3.py；python -B verification/recheck_recourse.py；python -B verification/protect_history.py；最后python -B verification/build_reports.py。请从仓库根调用完整相对脚本路径。本目录为审查产物，不是冻结模型/执行授权。sha256_manifest.csv覆盖全部本轮文件（自身除外）；所有旧成果保持原件，不复制冒充本轮求解。

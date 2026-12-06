# 联合审计交付索引

基线PR24 `194328c287ac6ca56fb3b07533f7a88d43128b42`；继承PR23 `70691e290ba75e713c73567899843f57d62a65b4`。独立目录和分支，不修改两份交付，不启动正式实验，不授权下一阶段。

| 要求 | 文件 |
|---|---|
| 联合审计报告 | [joint_admission_report.md](joint_admission_report.md) |
| 独立参数族来源审计 | [independent_parameter_family_audit.csv](independent_parameter_family_audit.csv)，39个语义族；[parameter_leaf_family_mapping.csv](parameter_leaf_family_mapping.csv)，7813条无遗漏映射；[inherited_114_family_audit.csv](inherited_114_family_audit.csv) |
| 汽车案例参数准入 | [automotive_parameter_admission.csv](automotive_parameter_admission.csv) |
| 三案例机制覆盖 | [shared_bom_mechanism_coverage.csv](shared_bom_mechanism_coverage.csv)，[synthetic_mechanism_findings.md](synthetic_mechanism_findings.md)，[static_baseline_cut_certificates.csv](static_baseline_cut_certificates.csv) |
| 竞争全文及原创性 | [literature_fulltext_originality_review.csv](literature_fulltext_originality_review.csv)，[literature_access_evidence.md](literature_access_evidence.md)，[theorem_literature_joint_comparison.csv](theorem_literature_joint_comparison.csv) |
| 公共预算适用性 | [public_budget_applicability.md](public_budget_applicability.md)，[public_budget_minimum_extension.csv](public_budget_minimum_extension.csv)，[public_policy_numeric_nontransfer.csv](public_policy_numeric_nontransfer.csv) |
| 理论贡献最终边界 | [final_theory_contribution_boundary.csv](final_theory_contribution_boundary.csv)，[t12_conditions_revalidation.md](t12_conditions_revalidation.md)，[t12_case_condition_matrix.csv](t12_case_condition_matrix.csv) |
| 正式实验准入矩阵 | [formal_experiment_admission_matrix.csv](formal_experiment_admission_matrix.csv)，[joint_admission_gate.json](joint_admission_gate.json) |
| 完整SHA256清单 | [sha256_manifest.csv](sha256_manifest.csv)，包含本目录所有交付文件，排除清单自身以避免自引用；外部源另列[evidence/external_source_sha256.csv](evidence/external_source_sha256.csv) |
| 静态证据 | [evidence/audit_static_checks.json](evidence/audit_static_checks.json)，[evidence/parameter_family_summary.json](evidence/parameter_family_summary.json)，原登记读取清单、HTTP获取日志、文献检索链、继承80项哈希验证 |

运行 `python docs/b1_r_joint_admission_audit/verify_delivery.py` 可只读验收。生成流程为 `audit_static.py` → `build_tables.py` → `finalize.py`；首次获取的来源日志保留，网络获取不应作为只读验收的一部分。2026扫描法规逐页视觉审阅；作者论文及大型法规原件仅本机缓存，公开URL与原件哈希均记录，仓库不重复分发作者稿。

本轮没有生成新机制参数或正式配置。准入：汽车BLOCK、三合成机制BLOCK、参数来源CONDITIONAL_GO（仅D类明示设计）、原创性BLOCK、公共预算BLOCK、正式实验BLOCK。CONDITIONAL_GO不是执行权限；`EXECUTION_AUTHORIZED=false`。

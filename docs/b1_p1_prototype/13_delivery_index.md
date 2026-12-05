# B1-P1交付索引

1. 01_implementation_specification.md：六项接口、有限事件模型及支持域。
2. 02_schema_and_field_dictionary.md、instance_schema_fields.csv：schema与单位/来源规则。
3. ../../src/prefab_b1_p1/：Direct模型、校验、风险、源编译、精确核验及硬授权入口。
4. 04_no_solver_verification_report.md、verification/：原始测试、XML和机器报告。
5. synthetic_instances/、hand_calculated_reference_results.csv、witnesses/、small_instance_hypotheses.csv：预先小例、独立答案、完整政策范围及手工轨迹。
6. 06_B0_mapping_and_regression.md、b0_release_mapping_audit.json：B0映射条件及未成立等价的反例。
7. 07_automotive_static_compilation.md、automotive_source_compilation.json：原XLSB重新读取的完整源结构。
8. 08_scale_and_algorithm_boundary.md、small_instance_static_size.csv：实际小模型规模及汽车结构上界。
9. 09_solver_validation_protocol.md、validation_task_manifest.json、protocols/：小例调用预算与预先规则。
10. 03_direct_milp_and_certification.md、10_execution_commands.md：资源、日志、失败及实际入口。
11. execution_authorization.json：默认false。
12. history_before_sha256.csv、history_integrity_after.json、sha256_manifest.csv：历史保护及本轮哈希。
13. git_before.json、git_after.json、worktree_change_classification.json：Git身份与既有/本轮修改区分。

formula_implementation_traceability.csv对应B1R.01–39；risk_parameter_register.csv对应小例实际风险参数；11_literature_gap_status.md及literature_acquisition_leads.csv保留合法渠道与UNKNOWN；open_issues.csv列严重程度；12_prototype_decision.json为本轮分层决定。

本轮所有可执行文件保存在D盘本仓库中。没有创建/合并PR，也没有把历史未提交工作归入本轮提交。SHA清单不包含其自身与Python缓存。

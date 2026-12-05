# B1-P1-R1交付索引

全部在本仓库`docs/b1_p1_targeted_remediation/`；可从`gate1_readmission.json`开始复审。

|要求|文件|
|---|---|
|整改报告及范围|targeted_remediation_report.md|
|终端固定接口|fixed_terminal_interface_audit.md|
|精确Q及8次审查|exact_q_evaluation_contract.md|
|资源系数适用范围|quota_coefficient_scope.md|
|额度与停止审计|staged_execution_ledger_audit.md|
|Gate 1逐调用清单|gate1_execution_manifest.csv|
|独立T3清单|t3_exact_q_supplemental_manifest.csv|
|回归报告|regression_test_report.md|
|版本化SHA|remediation_sha256_manifest.csv（不含自身，无递归自哈希）|
|准入判定|gate1_readmission.json|
|本索引|delivery_index.md|

支持证据：`baseline_identity.json`、`final_identity_audit.json`、`final_workspace_status.txt`、`historical_integrity.json`、`preserved_inputs.json`、`source_change_mapping.csv`、`original_delivery_manifest.csv`、`original_code/`、`frozen_35_model_parity.csv`。

执行控制：`gate1_protocol.json`、`gate1_authorization.json`（false）、兼容只读dry-run目录`gate1/`、`execution_commands.md`。T3独立协议：`t3_exact_q_supplemental_protocol.json`、`supplemental/policies/`及`specifications/`，未开实执行入口。

代码：`src/prefab_b1_p1/`，新模块exact_q.py、ledger.py、gate1.py；改动原5文件见映射。新测试`tests/test_b1_p1_remediation.py`。

完整验证输出：`verification/regression_summary.json`、`regression_test_results.txt`、`pytest_results.xml`、`independent35_regression.json`、`entrypoint_checks.json`。复核脚本均在`verification/`，不得运行旧报告生成main覆盖历史交付。`protect_baseline.py before`为已完成的原始备份步骤，禁止再次运行；after可独立复查历史哈希。

原数学规格、原193清单、35实例、213协议、B0/U0、历史独立验收及理论均保留；本轮manifest覆盖活动代码、新测试、完整本轮目录（除自身及缓存）。所有PASS仅属无求解器准入检查。

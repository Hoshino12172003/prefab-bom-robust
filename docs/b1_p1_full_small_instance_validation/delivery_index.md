# 阶段性独立验收交付索引

当前综合BLOCK，仅生成实际完成阶段和阻塞证据，不生成未执行的Gate 2/T3结果。

|文件|范围|
|---|---|
|gate1_independent_result_acceptance.md|阶段A独立验收PASS|
|gate1_result_recheck.json / gate1_rechecked_calls.csv|44调用及12例实际证据复查|
|historical_integrity_review.json|20,884项全量SHA|
|baseline_identity.json / workspace_status.txt|Git及未提交工作区/代码/输入/协议身份|
|gate2_execution_manifest.csv|原213清单减已执行44得到的剩余23/169，全部NOT_EXECUTED|
|gate2_authorization_record.json|未激活false，记录收到条件性许可但现有入口不支持|
|execution_entrypoint_gap.md / execution_entrypoint_blocker.json|真实拒绝路径、代码位置及最小后续工作范围|
|theory_evidence_register.csv|仅登记Gate 1范围证据，T3 PENDING|
|decision_extension_interface_status.md|接口已验证/待验证边界|
|b0_regression_status.md|完整域等价未成立，条件性数值回归待后续|
|full_small_instance_validation_report.md|综合阶段报告和实际计数|
|physical_model_freeze_readiness.md|冻结准入暂BLOCK|
|final_acceptance_gate.json|全部最终字段及未执行状态|
|sha256_manifest.csv|本轮交付SHA（不含自身）|
|verification/|零SDK的独立读取/枚举/MPS复核脚本及标签记录|

未生成：gate2_actual_call_ledger.csv、gate2_instance_results.csv、all35数值结果、t3授权及Q结果、t3排序证书，因为对应阶段没有执行。不得把静态枚举35例、Gate 1返回S或8次预期值填作这些数值结果。

Gate 1历史档案原目录保持：docs/b1_p1_gate1_validation/及experiments/b1_p1/gate1_runs/B1-P1-R1-GATE1-001/。本轮无新实验目录、无新真实求解、无ML、无合并。

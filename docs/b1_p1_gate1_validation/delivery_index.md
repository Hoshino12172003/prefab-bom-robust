# Gate 1交付索引

根目录：docs/b1_p1_gate1_validation/。优先阅读gate1_validation_report.md和gate1_acceptance_gate.json。

|编号|交付|
|---|---|
|1|targeted_independent_review.md|
|2|gate1_authorization_record.json（当前false；授权原件快照authorization_issued.json，关闭记录authorization_closure.json）|
|3|gate1_execution_manifest.csv（忠实保留冻结清单，其execution_authorized=false是原计划元数据；实际授权另见2）|
|4|gate1_actual_call_ledger.csv（真实44次，包含模型/参数/界/gap/规模/残差/认证/独立答案）|
|5|gate1_instance_results.csv|
|6|gate1_independent_answer_comparison.csv|
|7|gate1_physical_residual_audit.csv|
|8|gate1_information_structure_audit.md|
|9|gate1_objective_semantics_audit.md|
|10|gate1_theory_evidence_register.csv|
|11|decision_extension_interface_status.md|
|12|gate1_validation_report.md|
|13|gate1_acceptance_gate.json|
|14|sha256_manifest.csv（本目录全部交付和本次实验档案；不含自身）|
|15|delivery_index.md|

实验目录：experiments/b1_p1/gate1_runs/B1-P1-R1-GATE1-001/。ledger.jsonl为哈希链原账本；calls/为每调用原始结果；tasks/各实例有原日志、基础/逐调用MPS、逐层记录、模型规格、身份、结果、原归档清单及completion标志。没有覆盖旧实验。

附证据：targeted_review_gate.json、static_review.json、historical_sha_review.json、historical_sha_after.json、independent35_recheck.json、independent_runtime_audit.json、information_structure_witness.json、result_archive_audit.json、execution_statistics.json、execution_observation.json、workspace_before.txt/after.txt。verification/保存本轮只读复核/报告/委托原入口脚本及208项完整测试输出。

复核脚本与读取器不初始化Gurobi；prepare_authorization.py已运行一次不得重发，execute_and_observe.py因授权false及已有目录不能重跑。本轮授权关闭，不提供自动再授权或补算。需保留UNKNOWN/PENDING/BLOCK及NOVELTY_UNKNOWN，不因Gate 1通过升级模型冻结或创新性状态。

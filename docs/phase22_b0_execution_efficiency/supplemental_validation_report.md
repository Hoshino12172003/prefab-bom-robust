# 补充执行及交叉验证验收

```json
{
  "BASELINE_INTEGRITY": "PASS",
  "EXECUTION_BOTTLENECK_IDENTIFIED": "PASS_SCOPED_TIMING_LIMITS",
  "OPTIMIZED_EXECUTION_EQUIVALENCE": "PASS",
  "INDEPENDENT_CERTIFICATION_PRESERVED": "PASS",
  "RESOURCE_CONTROL_PRESERVED": "PASS_FROZEN_LIMITS_UNCHANGED",
  "REPLAY_PERFORMANCE_RESULT": [
    {
      "variant": "original_global_profiler",
      "n": 3,
      "median_seconds": 3.9166053999215364,
      "min_seconds": 3.9109073001891375,
      "max_seconds": 3.9217242999002337
    },
    {
      "variant": "targeted_timers",
      "n": 3,
      "median_seconds": 0.14570819959044456,
      "min_seconds": 0.14214549958705902,
      "max_seconds": 0.15103889955207705
    }
  ],
  "NR_RECOURSE_CROSSCHECK": "PASS_PREVIOUS_172",
  "L1_RECOURSE_CROSSCHECK": "PASS",
  "L2_RECOURSE_CROSSCHECK": "PASS",
  "L3_RECOURSE_CROSSCHECK": "PASS",
  "RISK_MECHANISM_ACTIVATION_COVERAGE": "PARTIAL_L1_OBJECTIVE_LOSS_111;L2_L3_RHS_AND_FLOW_CHANGED_BUT_NO_BINDING_OR_SERVICE_LOSS",
  "ANCHOR_REGRESSION": "PASS",
  "OPTIMIZE_CALL_COUNT": 30,
  "MECHANISM_PILOT_BATCH1_READINESS": "CONDITIONAL_REVIEW_AND_NEW_AUTHORIZATION",
  "FULL_MECHANISM_PILOT_READINESS": "CONDITIONAL_SEPARATE_BATCH_REVIEW_NO_EXECUTION",
  "REAL_CASE_ECONOMIC_CALIBRATION": "BLOCK",
  "REAL_CASE_OPERATIONAL_CALIBRATION": "BLOCK",
  "FORMAL_PAPER_EXPERIMENT_READINESS": "BLOCK",
  "FORMAL_SOLVER_EXECUTION_AUTHORIZED": false,
  "error": null,
  "ML_fits": 0,
  "CCG_modifications": 0,
  "old_results_modified": 0,
  "new_scope_authorization": false
}
```

L1/L2/L3的changed RHS、发生使用、约束紧性和相对于同完整PRE的NR=215服务差分别记录，不能把RHS变化直接当作经济激活。紧性本身也不证明全局目标因果。所有正负结果保留，不补选风险，不追加求解。

本轮授权已关闭，正式授权FALSE，完整Pilot未启动。最终材料哈希见sha256_manifest.csv，实际命令为python -B docs/phase22_b0_execution_efficiency/run_supplemental.py（不可重跑已完成尝试）；报告生成python -B docs/phase22_b0_execution_efficiency/finalize_report.py。

总准备/测试/回放/执行墙钟233.894秒；30次原生solver Runtime合计0.369秒。树内存采样峰值145031168字节；最低系统可用RAM17129254912字节。树资源采样仅覆盖正式补充执行段，不能冒充全流程峰值。

冻结补充任务的semantic_key沿用来源目录标签，不作新任务身份或扣重依据；权威身份为新task SHA256、context SHA256及model SHA256。实际风险参数由scenario_ids选中的冻结profile和归档context共同确定。没有更改已经运行的冻结任务JSON。

回放total_seconds还包含破坏准备变量后的拒绝检测；各子计时不覆盖该失败探针，也不应机械相加代替total。原方案全局观察器与去全局观察器方案使用同一输入、同一精确算法及三次交替测量。三次NR主见证并不覆盖所有55场景的失败类型；全套既有认证与恢复测试仍通过，但不声称穷尽所有可能故障。

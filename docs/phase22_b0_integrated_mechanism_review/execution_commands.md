# 实际执行记录（已完成，禁止直接重跑）

工作目录：`<REPOSITORY_ROOT>`。以下为本轮实际执行的独立入口，当前两类授权均已关闭；它们记录历史过程，不构成新的授权或恢复命令。

```powershell
python -B docs/phase22_b0_mechanism_pilot_batch2/execute_batch2.py
python -B docs/phase22_b0_risk_exposure_pilot/run_risk_exposure.py
```

只读交付核验（无求解器）：

```powershell
python -B docs/phase22_b0_integrated_mechanism_review/verify_delivery.py
```

结果汇总脚本不调用求解器，只从既有精确证书生成本轮新报告。任何新求解必须另行冻结、独立验收并授权，不得自动重跑上述历史入口。

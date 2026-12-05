# 实际命令（不构成重跑授权）

```powershell
python -B docs/phase22_b0_mechanism_pilot_batch1/execute_batch1.py
python -B docs/phase22_b0_mechanism_pilot_batch1/finalize_batch1.py
```

有既有run_identity或execution_evidence时执行器拒绝隐式重复。失败遵守冻结的READY_NEXT_STAGE/SOLVER_RUNNING恢复语义，须独立评审，不能自动重求解。

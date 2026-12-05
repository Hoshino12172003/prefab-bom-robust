# 实际执行记录

工作目录：`<REPOSITORY_ROOT>`。以下为本轮已经完成的命令，不是再次执行授权：

```powershell
python -B docs/phase22_b0_synthetic_solver_validation/validate_synthetic.py --baseline-gate
python -B docs/phase22_b0_synthetic_solver_validation/validate_synthetic.py --environment-preflight
python -B docs/phase22_b0_synthetic_solver_validation/validate_synthetic.py --freeze-plan
python -B docs/phase22_b0_synthetic_solver_validation/validate_synthetic.py --execute-plan
python -B docs/phase22_b0_synthetic_solver_validation/finalize_results.py
```

执行授权已撤销，--execute-plan再次调用会拒绝。环境阶段也不能在原目录重复运行：独立暂存目录及归档目录防覆盖。重跑须另行授权、新输出目录及重新身份核验，不覆盖本轮证据。

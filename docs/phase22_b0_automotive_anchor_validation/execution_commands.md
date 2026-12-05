# 实际命令

工作目录<REPOSITORY_ROOT>。以下是本轮已执行记录，不是新的重跑授权：

```powershell
python -B docs/phase22_b0_automotive_anchor_validation/run_validation.py --preflight
python -B docs/phase22_b0_automotive_anchor_validation/run_validation.py --execute
python -B docs/phase22_b0_automotive_anchor_validation/finalize_validation.py
```

失败任务不自动重解；当前独立授权已关闭。恢复或修复须先审阅失败证据和身份链。

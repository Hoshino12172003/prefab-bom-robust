# 实际命令与关闭状态

本轮实际执行：
```powershell
python -B scripts/prepare_b0_operating_regime_pilot.py
python -B scripts/run_b0_operating_regime_pilot.py --execute-scoped-pilot
python -B scripts/report_b0_operating_regime_pilot.py
```
工作目录<REPOSITORY_ROOT>。当前授权已关闭；上述前两入口均拒绝已有任务域的隐式重跑，不作自动恢复。不要将记录命令当新授权。报告脚本只读既有证书，不调用求解器。

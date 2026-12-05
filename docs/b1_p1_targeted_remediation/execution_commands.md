# 实际入口及权限

以下路径/参数已通过无SDK检查，记录见`verification/entrypoint_checks.json`。当前授权false，禁止将其改为true后自行运行。此文件不提供或执行授权命令。

```powershell
Set-Location -LiteralPath '<REPOSITORY_ROOT>'
$env:PYTHONPATH = 'src'
python -B -m prefab_b1_p1.gate1 dry-run --root . --protocol docs/b1_p1_targeted_remediation/gate1_protocol.json --authorization docs/b1_p1_targeted_remediation/gate1_authorization.json
python -B -m prefab_b1_p1.cli dry-run --directory docs/b1_p1_targeted_remediation/gate1
python -B -m prefab_b1_p1.gate1 status --protocol docs/b1_p1_targeted_remediation/gate1_protocol.json --run-directory experiments/b1_p1/gate1_runs/B1-P1-R1-GATE1-001
```

以下正式入口本轮仅验证false授权会在SDK导入及创建运行目录之前拒绝。未来必须另行明确授权并填齐绑定代码/协议/任务/额度/运行路径的独立授权身份，本轮不能执行优化：

```powershell
python -B -m prefab_b1_p1.gate1 run --root . --protocol docs/b1_p1_targeted_remediation/gate1_protocol.json --authorization docs/b1_p1_targeted_remediation/gate1_authorization.json --run-directory experiments/b1_p1/gate1_runs/B1-P1-R1-GATE1-001
```

未来如在已认证任务边界显式暂停，恢复使用同一命令附加`--resume`。`--stop-after-tasks 1`可在下一个完整认证任务后暂停，不改变44次总额度；其行为已由临时目录mock集成测试覆盖。任务内部中断、未知预留、未认证结果或持续错误不能用`--resume`自动重跑，必须独立审查。不得更换输出目录绕过账本。Gate 2、8次T3补充均无此入口授权。

# 本轮已测试的本地入口

在PowerShell中：

```powershell
Set-Location -LiteralPath '<REPOSITORY_ROOT>'
$env:PYTHONPATH = 'src'
python docs/b1_p1_prototype/verification/run_checks.py
python -m prefab_b1_p1.cli dry-run --directory docs/b1_p1_prototype
```

这两个入口均不加载Gurobi。全保护文件复核：

```powershell
python docs/b1_p1_prototype/verification/protect_history.py after
```

未来真实执行入口已经存在，但**本轮禁止启动**。以下命令仅用于验收false授权会被拒绝；输出目录在拒绝时不会创建：

```powershell
python -m prefab_b1_p1.cli execute --directory docs/b1_p1_prototype --case no_risk --output docs/b1_p1_prototype/not_authorized_probe
```

后续必须人工审核任务manifest、35份小实例及对应协议，另行明确授权并记录授权者/时刻/模型允许表/协议与代码SHA，才可采用真实入口。本轮不提供一条自动把false改成true并启动优化的命令，不复用旧Oracle pilot授权。

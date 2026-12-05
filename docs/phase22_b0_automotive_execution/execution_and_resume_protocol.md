# 执行、证据及恢复协议（本轮未授权）

实际入口为`scripts/run_b0_automotive_anchors.py`。默认/--dry-run只核验冻结输入、报告11锚点/111调用上限，0 SDK；--execute必须另给独立run授权和输出目录。禁止把docs里的FALSE模板原地开启；队列只允许experiments/b0_mechanism_anchor_runs的新run，真实授权须在该run内。授权FALSE先拒绝，身份错误停止，队列结束或异常均撤销独立run授权并生成run SHA清单。完整pilot不在当前允许清单内。

单worker排他锁、逐任务nonce attempt目录，旧失败attempt不覆盖。先核验全部输入，构建和SDK前检查冻结OS资源门，逐任务重新建原生模型。ASCII暂存只供原生日志/MPS，Python归档可用仓库中文路径。模型/环境关闭后归档日志、逐文件SHA相等才删除暂存；失败时保留未验证的证据，不能为腾盘删失败日志。

每attempt还保存原始有理模型规格、完整输入上下文、变量别名与行索引缩放规则，均无损gzip并登记SHA，保证原生v/r名称可以还原。每阶段保存原始snapshot（含全部列、上下界、状态、gap、统计）、MPS和独立证书。大列向量和原始MPS无损gzip；MPS解压字节SHA必须等于原文件再删除暂存。result摘要引用原始列文件，避免再次复制12份大场景向量。最终任务CERTIFIED仅在日志/模型归档和SHA完整后写入。

checkpoint是原子替换的payload+SHA包，包含任务/模型/上下文/配置/源码身份及阶段文件hash。唯一临时名、flush/fsync并关闭句柄；仅WinError5/32/33有限退避0.1/0.2/0.4/0.8/1.6/3.2秒，逐次写retry日志，超过上限抛错，不非原子覆盖。记录优化intent与真实native方法调用计数，状态写入失败发生在调用前时不误记一次实际优化。

恢复规则：已CERTIFIED且全身份/文件SHA有效直接读取，0重复优化；明确在阶段认证提交后干净中断，可以新环境重建模型、重放精确固定层级并重新核验旧见证，再从未完成阶段继续。若停在SOLVER_RUNNING且无已提交结果，实际调用/结果不明，停止人工审查，**不自动重解**；超时/未认证失败、checkpoint损坏和部分关键面也不静默重跑。保存全部attempt，不把重试当独立科研样本。

以下是本轮可执行且已测试的无求解器命令：

```powershell
python -B scripts/run_b0_automotive_anchors.py --dry-run
python -B -m pytest -p no:cacheprovider -q tests/test_b0_parametric.py tests/test_b0_backend.py tests/test_b0_mechanism_adapter.py tests/test_b0_automotive_execution.py
```

--execute/--resume已实现，但本轮不提供自动授权操作，不运行真实SDK。后续显式授权须固定本目录配置/源码/锚点哈希，首批按anchor_task_manifest顺序；失败即停止，不自行扩大资源或66规格。所有mock原生壳/文件模拟结果标为mock，不能作为汽车结果。

# 无求解器回归报告

实际检查208项全部通过，失败0，跳过0：原B1-P1 86、B0 54、B1-R理论30，新增接口/账本38。pytest收集178个唯一节点（140原有+38新增），另由unittest执行原B1-R理论30；没有重复节点或将参数内断言另计为测试。

执行：`python -B docs/b1_p1_targeted_remediation/verification/run_verification.py`。完整输出`verification/regression_test_results.txt`、JUnit `verification/pytest_results.xml`及机器汇总`verification/regression_summary.json`。SDK导入阻断器未观察到任何导入尝试，Gurobi模块未加载。

另独立重跑原物理事件有限枚举器35例（只导入其函数，不运行会改写旧目录的main），与旧独立答案全部一致；此35例一致性复核不重复计入208单元检查。35模型矩阵/目标/元数据指纹与旧manifest相同。未修改原测试代码、实例、预期目标、风险或理论文件。

额外四项CLI契约检查（新dry-run、旧兼容dry-run、未启动状态、false授权拒绝）见`verification/entrypoint_checks.json`，均通过，同样不混入208测试计数。正式运行目录未创建。

开发中首次完整回归的测试断言已通过，但报告计数器漏识别JUnit的`tests.`前缀，导致分类显示0。保留`verification/development_counting_issue.json`，修正统计代码后重新完整执行得到上述208；没有修改任何测试期望值来通过检查。

历史20,884项SHA全量扫描通过，见`historical_integrity.json`。原193清单字节不变，其中5项授权修改的源文件原字节已在`original_code/`保留，其余原交付仍原位匹配；不可将“193项原位均不变”作为整改后的结论。`source_change_mapping.csv`逐项关联改前/改后哈希。最终再核验所有登记保护输入、5项映射及193原交付的原位或备份可恢复性。

未执行：真实Gurobi初始化、Gate 1/Gate 2、T3实求解、汽车网络优化、ML。它们不计为通过，也不计为跳过单元测试。Gurobi初始化=0、optimize=0、ML fits=0。模拟session的调用次数属于测试，不是Gurobi调用或精确科研标签。

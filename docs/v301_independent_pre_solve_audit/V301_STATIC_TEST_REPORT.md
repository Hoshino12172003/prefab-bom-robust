# V3.0.1 静态测试复现

**状态 PASS。** 当前工作区原有两套静态测试共 40 例，实跑 40 通过、0 失败、0 跳过，进程退出 0。适配测试 34、Direct 前置测试 6。测试运行 Python 3.12.7、pytest 9.1.1，隔离外部 pytest 插件和缓存。完整终端包含命令、环境、收集结果及逐项 PASS。 [完整 pytest 终端日志](V301_STATIC_TERMINAL.txt)

先检查两个测试文件、其引用的 V3.0.1 模块和 pytest 配置。上述路径没有 Gurobi 导入、初始化、优化调度或 Direct runner。旧代码中名称类似 Direct 的 `direct_preflight` 只有静态编译、文件散列和有限解析枚举。未调用其它历史测试入口。独立数学程序只导入标准库。对适配的专门负例仅构造内存实例。 [独立枚举、校验与负例日志](V301_INDEPENDENT_TERMINAL.txt)

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
python -m pytest -p no:cacheprovider -vv -ra tests/test_v301_unified_input.py tests/test_v301_direct_preflight.py
```

覆盖情况包括原输入、NULL、订单聚合、BOM/运输守恒、日槽能力与恢复、两级门槛对同一实物追索、库存相位、采购成本和预算。现有通过项有四个需要单独解释的缺口：

1. 完整 Direct 系统尚不存在，无 MILP 矩阵、真实终止状态、证书、授权和三层顺序数值回归。
2. RECEIPT 的已有测试仅验证拒绝和少数符号边界；本轮补齐数学额度与库存链验证，真正的时钟后端仍欠。
3. 新 BTO 冲突探针发现冻结测试缺少单源交付库存排他负例。该缺陷通过仅在内存的代表反例复现。原有 40 项仍全通过，但不能覆盖这一接口错误。
4. PRE provenance 必须经共同政策核验入口。单独的 POST 回放可接入调用者提供的保护库存，只能证明其给定下的追索可行。个别场景不可行以及未认证状态在未来 Direct 层要分别实测。

测试证据与项目基线均留档。Gurobi init=0、optimize=0、Direct 调用=0/18、所有已有执行授权=false。 [完整代码审查](V301_CODE_AUDIT.md)

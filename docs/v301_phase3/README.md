# V3.0.1 Phase 3 · Direct 整数展开与构模验收

**静态验收通过，数值验收未执行。** 2026-12-13 在独立工作树完成。Phase 2 分支 codex/v301-phase2-isolated-20261213，以 194328c287ac6ca56fb3b07533f7a88d43128b42 为父，提交 221417f83834a9ba8f2289714d6e94f78df548c6。65 个新增文件与隔离索引逐字节一致，最大 9,500,597 字节。含派生网络、文献链接和审计日志中的本地路径，不含原始 PDF/XLSB、备份包、密钥或许可证文件。GitHub 可读取父提交。仅尝试向 origin 推送同名 Phase 2 分支一次，HTTPS 返回 “Recv failure: Connection was reset”。**REMOTE_BACKUP_PENDING**，未确认远端新引用。Phase 3 在 codex/v301-phase3-direct-milp 单独提交，仅本地保存。

## 输入和边界

[旧清单](../../experiments/configs/v301_direct_validation_manifest_phase2.json) 的完整数学输入独立于答案。[新清单](../../experiments/configs/v301_direct_validation_manifest_phase3.json) SHA-256 为 6318fbceeea87aa1955f07346b2d8f12a471bdf55de0b6aba4644022e4b399eb。contract 绑定旧清单、源码、证书、profile。逐调用摘要再绑定旧调用、输入、时钟、矩阵、目标和前序摘要。每个试例重新开始锁链。此前清单内的后端未就绪状态作为历史事实保留。

三个外部依赖均已按 [Phase 2 清单](../v301_phase2/V301_PHASE2_SHA256_MANIFEST.txt) 复核。上一级 XLSB 是 Case A 结构溯源输入，E 盘 V3.0 PDF 是数学版本来源，d791802 的风险协议 Git blob 供历史来源比对。重做全套来源检查要保留它们。仅构造 G1/G2 使用仓内 6 份 full_input 和独立证书，不加载这三项，不从 V3.3 继承风险。按本地冻结字节检出，避免行尾自动转换。

## 公式与机制覆盖

代码均在 [src/prefab_v301](../../src/prefab_v301/)。通用入口 Direct(Input(...), env)，接受 adapter.compile_instance 的 Instance。另有 direct_input.fixture 转换小例。按订单资格排除无订单的终装，分场景能力的逐项最大值仅用于小例输入上界校验，不增加情景。求解矩阵不读目标答案。

|数学合同|代码和实际矩阵|G1/G2 与其他覆盖|
|---|---|---|
|原式 (3)–(9)，PRE 形成|direct_milp.Direct._block，x、flow、I、day、total 和终端 I 上界，非资格状态强制为零|G1 多级转化、共用 G，G2 空准备及日零到货。现有适配合同 E=0，非零正常库存拨用未实现|
|(10)–(11)，费用|采购、运输、加工启动量乘增量单价，负日收盘在手量乘 holding，最小公倍数换为整数刻度。budget 与 L3 共用 cost|六例每单位16刻度，17/16 超预算反例。没有另计状态总价值、POST 成本或在途费用。大例需另核缩放和总和数值范围|
|(12)，揭示|PRE 只生成一次。最后 PRE 在手、期初普通库存与独立历史批次按日相加，receipt/slots 约束当日消费前峰值|各小例有普通库存。历史在途、库容另用构造测试。非负日零到货使到货后检查涵盖到货前共同上界。历史批次不作为新增采购或新配额占用|
|(13)–(16)，POST|每个有效情景独立 x/I。启动扣直接投入，提前期后增加全部产出。arrival 后按 zero_order 逐个核 take/put/instant，再启动正提前期活动，最后交付。后两类只减少在手，共同日终非负足以禁止透支|G1 共用工艺及分品装配，G2 完整采购链。UPPER/FIXED 与零日采购另测。任意多输出、复杂零日链和完整大网未数值验证|
|(17)–(20)，BTO|verification.validate_bto_bindings 校验资格，订单释放后才建终装和 y。每个 y 同时从成品 flow 和独立 order 余额扣一次。OTD 累加至截止日，BD 从截止日到 H−1 对日末 U 求和，末日余量另记|按 [修订版](../v301_phase2/V301_PHASE2_MATH_REVISION.md) 取代原式 (20) 的 d+1。小例独占绑定。显式同配置池有既有回放测试，多来源替代交货未启用|
|(21)–(23)，三级目标|floor、ceiling、lockOTD、lockBD，direct_stages.Stages|同一情景同一追索同时满足两锁。不同极值情景无需相同。各级模拟及矩阵通过，真实最优证书未测|
|(25) 起，风险|adapter.compile_scenarios 或小例 post_caps → 各情景各日有效 RHS，约束按资源加总，日0完整轨迹揭示|有限轨迹。没有连续对抗器、动态情景树或事前预知。未实现独立仓库损毁、历史在途延迟或现金支付过程|

### 采购时钟

活动日 t 属于 PRE 的 −W 至 −1 且 t+L≤0，POST 属于 0 至 H−1 且 t+L≤H−1。PRE 到 0⁻ 后不再启动，禁止新准备在制跨越揭示。采购专用资源集合由调用者显式提供，其他资源均在启动日计。START 扣 t，RECEIPT 扣 t+L，L=0 两者同日。PRE 收货日历必须显式含 0⁻，不能借 POST 日 0。两种时钟均按启动计承诺及准备费，实际到货才能用。分期总量单独约束，若给定额外全程合同，则每个情景分别限制共享 PRE 加本情景 POST 用量。冻结小例没有附加合并合同。收货约束指新采购日槽，真实月台共享能力及既有合同占用需另取证。G1 使用已证明等价的 START 计一次，G2 两种口径独立，不据成绩选择企业解释。

### 接口与数值认证

direct_stages.configure 加载拟议单线程、Seed 0、30 秒、软 1 GB 和硬 2 GB 求解器内存、零双 Gap、可行性 1e−8、整数 1e−9。内存限制不代表 Python 进程上限。Stages.inspect_stage 检查矩阵及前序证书。accept 的正式路径只读取真实模型状态，不接受模拟输入。逐级要求 OPTIMAL、有解、零 Gap、原始残差合格、整数还原后逐行精确成立、incumbent 与未取整界均符合目标刻度、独立账本和答案一致。先最大化 z，认证后 z 等式锁定，再最小化 b，认证后锁 b，最后最小化整数准备费。L1 的 b 可以松弛，报告使用实际日终账。失败关闭链，save 将失败状态及已认证层写入独立目录，模拟数据单列。原始联合追索只标 FEASIBLE_TRACE_NOT_EXACT_Q。

静态导出只用前层手算值构造后层的待验矩阵，不给当前目标预设答案。未提供正式调度器、调用计数与签名授权入口。未来须另行确认 solver_version、授权、核对代码与清单摘要、持久化调用前账本、原始日志和失败现场。禁止把模拟记录当启动许可。当前认证接口针对有独立答案的小例，尚未建立无已知答案大例的数值准入程序。

## 实际矩阵与独立验证

[完整测试日志](V301_PHASE3_TEST_LOG.txt)。Python 3.12.7、Gurobi 13.0.1。原 56 项与新增 37 项合计 93 通过，0 失败，0 跳过。以下列 L1，L2 和 L3 每次各新增一个等式和一个非零系数，列数不变。18 份 LP 导出到临时目录并检查非空，不纳入 Git。

|实例|整数列|行|非零|相同行数|独立回代|已知 OTD / BD / PRE|
|---|---:|---:|---:|---:|---:|---|
|K0|284|470|1468|13|108|1 / 1 / 7⁄2|
|K1|284|470|1468|13|108|1 / 1 / 5⁄2|
|RECOVERY START|314|507|1458|29|14|0 / 1 / 0|
|RECOVERY RECEIPT|314|507|1458|29|15|1 / 0 / 0|
|BOUNDARY START|123|191|519|5|2|1 / 0 / 1|
|BOUNDARY RECEIPT|123|191|519|5|1|0 / 2 / 0|

相同行按方向、右端及稀疏列完全相同计算。两场景的日零到货前缀共用 PRE，10 个状态和 3 个节点界可重复；单产品部分日期共享装配与分品装配额度相同，恢复例另有16行、边界例5行。保留不同物理资源。无重名逻辑索引、孤立列或 Big-M。各列有整数上下界。direct_check.matrix 取实际列、行、方向、RHS、系数和目标，哈希锁定，测试抽查关键行。哈希可查漂移，不单独证明公式正确。

独立于构模器，direct_check.witness 直接从历史启动、交付账按完成日期重建在手与余额，另用 Phase 2 replay 检查日内顺序和物料资格。RECEIPT 单独验收货负载，对旧回放器只放松已另验的采购启动日额，保留总合同。G1 每例全部10种终态的108条 PRE 各配同终态代表追索。G2 核对42条日期记录，32份可行见证回代（其他情景填空动作并按真实未交计），另4次完成越界、5个零槽、1个持有致超支。每个三级代表计划均对实际矩阵整数回代，零违反，费用、一级和二级均与独立证书一致。没有用全部可能追索验证矩阵完备性，亦未得到任何求解器全局最优证明。

### 复核方式与准入

在独立工作树 PowerShell 中仅做构模与测试：

~~~powershell
$env:PYTHONPATH="$PWD/src"
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD="1"
python -B -m prefab_v301.direct_audit
python -B -m pytest -p no:cacheprovider -vv tests/test_v301_unified_input.py tests/test_v301_direct_preflight.py tests/test_v301_phase2_bindings.py tests/test_v301_phase2_identity.py tests/test_v301_phase3_direct.py
~~~

- DIRECT_BACKEND_STATUS、START_BACKEND_STATUS、RECEIPT_BACKEND_STATUS 均为 IMPLEMENTED_STATIC_PASS。
- G1_READINESS 与 G2_READINESS 均为 READY_FOR_INDEPENDENT_REVIEW。6 与 12 次分别申请，不自动连跑。
- FULL_MODEL_COVERAGE 为 PARTIAL。A/B BASE 仅编译输入和验身份，17 项企业缺口不变。完整网络内存、数值范围、追索可行性、成本与采购企业解释未认证。
- GUROBI_OPTIMIZE_COUNT=0，FORMAL_DIRECT_CALL_COUNT=0/18，EXECUTION_AUTHORIZATION=false。没有正式实验。

# V3.0.1 求解前独立代码审计

日期为 2026-12-12。仓库 `D:/chatgpt/供给侧BOM/prefab-bom-robust`，Git 远端 `Hoshino12172003/prefab-bom-robust`。实际分支 `v2.5-phase1-numerical-certification`、HEAD `02143f46cab6e6a173a0f495e21b20d21311096f` 均与预期一致。开始保留现有 7 个跟踪修改及 21,969 个未跟踪路径。两个 V3.0.1 子阶段的文件仍为工作区产物，模型身份由实际文件的 SHA-256 一并确定。

实查范围包括 `src/prefab_v301/` 下 5 个 Python 文件、2 个静态测试、G1/G2 计划、Case A/B 冻结 JSON、参数登记与 ID 映射、V3.0 PDF、数学修订说明及前置审查。逐项输入及输出哈希见 [SHA-256 清单](V301_SHA256_MANIFEST.txt)。原 XLSB 和 PDF 源一致性在当轮再次复核。未执行计划调用，三个 manifest 层级及原配置的授权继续为 false。

## 模型与代码证据

| 审查项 | 数学定义与实际实现 | 证据与限制 | 判定 |
| --- | --- | --- | --- |
| 多层 BOM 守恒 | START 扣 $g_{sa}u$；出品按 $h_{sa}u$ 收入完成日；逐事件在手 $I\ge0$。同一物料状态汇合共用。 | `audit_case_a` 用直接 BOM、原组工艺与拓扑复核源配方；`audit_case_b` 独立检查多产品配方；`replay` 按实际状态转换。负例含同一 G 重复消耗、错模块与运输变料。此实现覆盖候选已声明的资格及流，不含未启用替代来源。 [源与回放](../../src/prefab_v301/verification.py#L178) | PASS（静态） |
| 采购/运输/转换 lead | START 以 $s$ 计，正 lead 的 $s+L$ 才收料，零 lead 依拓扑同日期完成。运输同 SKU/数量改节点。 | `Instance.start_days` 限制允许日期，`validate_instance` 拒绝非整数提前期和运输变料，`replay` 将正 lead 产出独立排程。测试覆盖 W=22、缺料、短 W 及最末窗。 [实例与时间域](../../src/prefab_v301/adapter.py#L210) | PASS（静态） |
| 库存位置与批次 | 已见开仓普通库存和历史在途始终按独立 lot；当日开仓及历史收货各入一次。 | `validate_instance` 检查 lot ID 唯一、合法状态及来源；`replay` 分别汇入 `opening_lots` 和定时 `history`。82/117 源批次、日 0 和共同库容已有负例。新增流按节点/SKU 归账，没有启用逐件锁放/质量标签。 [批次及界](../../src/prefab_v301/verification.py#L33) | PASS（候选范围） |
| PRE/POST 边界和非预见性 | PRE 负日 START、最迟在 $0^-$ 完成。POST 从日 0 启动；同一 PRE 服务所有有效情景。 | `start_days` 排除 PRE 日 0 启动与跨界；`joint_objectives` 先回放唯一 PRE，再把其终端状态传入全部 POST。`replay(POST,protection=...)` 只检查外部提供的状态合法性，其调用者须先认证该保护库存。这一入口单独使用不能证明真实准备可行。 [联合回放](../../src/prefab_v301/verification.py#L433) | PASS（联合回放）；Direct BLOCKED |
| 日内事件 | 收完工/到货、零 lead 拓扑、其余启动、交付、日终；同一天的能力按资源累计。 | `zero_order` 用依赖拓扑并拒循环；`replay` 先 receipt 再扣料；`_load_bounds` 对同日负荷与总量核对。G2 日 2 物流可消耗刚到货的 G。已测零环和同日争用。若业务要求指定不同拓扑角色的细粒度事件槽，需另定义。 [拓扑](../../src/prefab_v301/verification.py#L22) · [资源](../../src/prefab_v301/verification.py#L321) | PASS（静态） |
| START 配额、承诺与费用 | 日限和阶段累计合同分别约束，均由启动量计。PRE 增量费用按启动及实际负日期末暴露记 $C^P$，收货不再加采购费。 | `Activity.uses`、`_load_bounds`、`replay` 已执行；Case A 是合成启动代理、Case B 日采购与总购量分开。预算覆盖及 7.99 边界测试通过。源企业付款日和月台能力未提供。 [费用账本](../../src/prefab_v301/verification.py#L353) | PASS（适配/回放）；Direct BLOCKED |
| RECEIPT 配额 | 日占用使用 $q_{a,t-L_a}$，合同和费用仍计原启动；有独立 $0^-$ 收货槽。 | 冻结 G2 记录 `materialized_purchase_charge_offset=1`，数字证书可验证。`compile_instance` 对非 START 明示拒绝。现有 `BUY` 单位显示仍沿用 starts/day，未来 RECEIPT 接口应显式区分日计费事件及其资源语义。 [时钟门](../../src/prefab_v301/adapter.py#L255) · [时钟证书](G2_CLOCK_CERTIFICATE.md) | BLOCKED |
| 订单释放、截止和 BTO 资格 | 终装、配送不早于 $r_o$；整数交付之和 $\le D_o$，OTD 与 BD 以源承诺日期判定。单源 BTO 要求每订单有唯一归属的成品状态。 | 冻结 A 5 套释放及 B 最小例对账通过。新内存反例把 A 的交付状态改为 B 的成品状态，A 的装配输出也改为同态。`validate_instance` 接受此重复状态，POST 只执行 B 装配便可交 1 辆 A。原因是 `order_outputs` 用集合折叠重复状态、无排他性检验。冻结数据状态唯一，证书未受到影响。 [资格及回放](../../src/prefab_v301/verification.py#L33) · [可复现反例](probe_adapter.py) | FAIL（通用输入防护）；冻结数据 PASS |
| OTD | $\sum_{o,t\in[r_o,d_o]}y_{ot}$，同截止日交付计入。 | `replay` 在扣成品与订单余额后按日期计数。独立 G2 四个夹具及 G1 294 条情景/交付日见证重算一致。 [回放](../../src/prefab_v301/verification.py#L353) | PASS（静态） |
| BD | V3.0.1 以 $[d_o,H-1]$ 日终余额计，未交累计至观察边界 $H$ 并保留末期欠量。 | `replay` 用 `o.due <= t`，`direct_preflight._metrics` 用 $s-d$ 或 $H-d$。原论文 PDF 式 (20) 则从 $d+1$ 开始。不同版本不得共享 BD 证书。 [版本审计](BD_FORMULA_CONSISTENCY_AUDIT.md) | 候选静态 PASS；跨版本 FAIL |
| 三级词典序与锁定 | 依序 max 最坏 OTD、在全场景 $OTD\ge z^*$ 下 min 最坏 BD、在两锁下 min PRE 成本。 | `joint_objectives` 的服务和 BD 在同一场景的同一追索上验证。没有求解器实例、模型矩阵、最优性/不可行性状态及锁值执行器。现有 `direct_preflight` 仅生成任务及参考证书。“OPTIMAL”“gap”“incumbent”是未来结果字段。 [代码范围](../../src/prefab_v301/direct_preflight.py#L394) | 静态锁 PASS；Direct BLOCKED |

## 准入决定与整改

- **必须修改的代码**。未来 Direct 适配前，在单源 BTO 模式主动拒绝两个订单共享同一交付成品状态，以及重复装配身份；若要支持共享成品则必须另证分配模型。增加上述交叉供货负例。正式入口应只接受上一层有效证书及绑定的 PRE，防止单独 POST 校验结果被当作完整两阶段可行证书。
- **仍缺的实现**。没有 V3.0.1 Direct builder/runner、逐阶段数值证书及鉴权，均 BLOCKED。RECEIPT 需显式日槽映射、0−与0+的共享/分割关系及风险施加对象。G1 仅需数学证明下等价的 START 即可作为后续最小开发入口；G2 两口径须分别实现与审核。
- **人工判断**。确认是否采纳 BD 从截止日收盘起计及观察边界 $H$；确认何时需要将 DAILY BUY解释为供应商启动、接收完成或两种独立资源；冻结独立日0槽及 BTO 资格。如果以后启用多个交付来源、企业成本和实际释放日，本轮没有相应证书。
- **需重建或核验**。采用新的批准接口后，应新增带版本签名的 Direct 输入清单、公式身份、solver profile、调用锁链及结果 schema，并复核每份 SHA-256。本轮只生成候选 BD 附页、证书和审计资料。详见 [BD 影响及失效范围](BD_FORMULA_CONSISTENCY_AUDIT.md)。

本轮实际 Direct 调用 0/18，Gurobi Optimize=0，执行授权未改动。工作区仅新增独立审计目录。

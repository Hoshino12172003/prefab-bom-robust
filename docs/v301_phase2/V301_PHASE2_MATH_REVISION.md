# V3.0.1 Phase 2 数学定义

**判定为 PASS。** V3.0.1 正式采用日终 BD 约定 `V301_BD_EOD_INCLUSIVE_DUE_V1`。原 V3.0 PDF 及式 (20) 保留为历史版本。上一版 V3.0.1 候选的实际静态计算已采用相同数值口径，本轮闭合的是公式和新身份。

原 PDF 第 5 页式 (18) 写明 $U^\omega_{o,r_o-1}=D_o$、$U^\omega_{o,t}=U^\omega_{o,t-1}-y^\omega_{o,t}$。其中 $U$ 已扣除第 $t$ 日交付，表示日末未交。第 6 页式 (20) 原从 $d_o+1$ 计同一余额，漏掉第一个延期日。 [前次 PDF 审计](../v301_independent_pre_solve_audit/BD_FORMULA_CONSISTENCY_AUDIT.md)

响应日 $t=0,\ldots,H-1$，每期一日。$H$ 是最后一次日终结算后的观察界：

$$
U^\omega_{o,t}=D_o-\sum_{s=r_o}^{t}y^\omega_{o,s},\qquad
\mathrm{BD}_{\omega}=\sum_o\sum_{t=d_o}^{H-1}U^\omega_{o,t}.
$$

到期日交付仍计 OTD。已交一辆贡献 $\max(0,s-d_o)$，未交一辆计 $H-d_o$。末日收盘未交量 $\sum_o U^\omega_{o,H-1}$ 另报车辆数。对同一固定追索，两公式之差是 $\sum_o U^\omega_{o,d_o}$，可能随策略变化，不能给所有结果统一加一个常数。

手算一辆、$d=2,H=5$。日 2、3、4 交付时的余额序列分别为 (0,0,0)、(1,0,0)、(1,1,0)，得到 0、1、2 车辆日。窗末仍未交为 (1,1,1)，计 3 车辆日且未交 1 辆。适配检查、生产回放及旧静态参考分别用同一公式口径的常量、日终方法与交付日期差方法。两套独立重算程序按不同方式演算，并保持原文件不变。 [手算表](V301_BD_MANUAL_TESTS.csv) · [公式代码](../../src/prefab_v301/formula.py) · [机器可读定义](V301_PHASE2_FORMULA_CONVENTION.json)

目标仍逐级最大化最坏 OTD、最小化最坏 BD、最小化准备费用；每个情景的同一追索同时受前级值约束。本轮没有为此实现 Direct 或 RECEIPT 后端，两者继续 BLOCKED。 [公式与调用身份](V301_FORMULA_IDENTITY_UPDATE.md)

起始分支为 `v2.5-phase1-numerical-certification`，HEAD `02143f46cab6e6a173a0f495e21b20d21311096f`。已有 7 个跟踪修改与 21,985 条未跟踪路径保留。原 PDF、两套参数、旧 Manifest 与历史证书字节未改。 [SHA-256 清单](V301_PHASE2_SHA256_MANIFEST.txt)

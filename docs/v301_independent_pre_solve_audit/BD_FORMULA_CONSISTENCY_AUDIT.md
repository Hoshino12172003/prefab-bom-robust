# BD 公式版本一致性审计

**跨版本一致性为 FAIL。V3.0.1 现有静态计算内部一致，为 PASS。Direct 实际计算仍 BLOCKED。** 没有将跨版本差异视作本轮 G1/G2 数学证书失败，也没有编辑 PDF 或任何冻结文件。

| 位置 | 实际起点与证据 | 判定 |
| --- | --- | --- |
| 原 V3.0 PDF 第 6 页、式 (20)，SHA-256 `c340faa9eb6eb53c1cba336ecf34f597b2e9940e1ff447627ecacf05314a6132` | 逐页渲染读出 $\sum_{t=d_o+1}^{H-1}\Delta_t U_{o,t}^\omega$。式 (18) 的 $U_{o,t}$ 为日终余额。 | 与候选不同 |
| [数学修订建议 §1.3](../V3.0_math_revision_and_parameter_sources.md#13-用期末余额累计延期车辆日式1723) | 明示 $\sum_{t=d_o}^{H-1}U_{o,t}^\omega$，末日收盘后观察至 $H$。 | 候选一致 |
| [V3.0.1 前置审查 §5](../v301_preconditions_and_caseB_exact_witness_audit_v1.md#5-订单释放到期日和延期车辆日) | 日终口径；到期次日交付 1，未交持续至边界。该文件实算哈希 `4924bd317f0e9f79b4ff13bdd89249780f6a83f6655d9977bc34934a8f714ac1`。 | 与 manifest 的 `formula_convention_sha256` 相同 |
| [冻结 Direct 验证清单](../../experiments/configs/v301_direct_validation_manifest.json) | 六 fixture 的 `post_backlog_clock` 为 due through H-1 end-of-day inclusive。实算所有 fixture、参考身份及原 SHA 均匹配。 | 候选一致 |
| [适配回放](../../src/prefab_v301/verification.py#L414) | 在交付扣减余额后，`if o.due <= t` 从截止日收盘计，`terminal_unfilled` 单列。 | 候选一致 |
| [Direct 参考程序](../../src/prefab_v301/direct_preflight.py#L279) | 已交 $s$ 算 $\max(0,s-d)$；未交用 $H$。真实 Direct 求解器实现当前缺失。 | 参考一致；真实 Direct BLOCKED |
| [新独立枚举](enumerate_witnesses.py) 与 [事件验证](verify_witnesses.py) | 第一套直接用日期差；第二套按每个收盘余额逐日加总。两者还保留原式 $d+1$ 数值用于对照。 | 候选一致 |

### 手算反例与窗末归属

单车，$d=2,H=5$。每组均先入账当日交付，再扣减日终未交。到期日交付时，两版本均给 0。次日即日 3 交付，日 2 收盘欠 1，而日 3 收盘已为 0，原式给 0，候选给 **1**。末日 4 才交，原式给 1，候选给 2。至边界仍不交，原式给 2，候选给 **3**，另外报告末期未交 1。多车情况下，固定同一追索时的差额恰是各订单截止日收盘余额之和 $\sum_o U_{o,d_o}^\omega$（当前为每日）；因此不同策略的影响可能不同，不能给所有 BD 统一加常数。

### 影响与候选修订

| 试例 | 候选 $z_2$ | 若照原 PDF 式 (20) 重算 |
| --- | ---: | ---: |
| B_T3_N2_K0 | 1 | 0 |
| B_T3_N2_K1 | 1 | 0 |
| B_BUY_RECOVERY_START | 1 | 0 |
| B_BUY_BOUNDARY_RECEIPT | 2 | 1 |
| B_BUY_RECOVERY_RECEIPT | 0 | 0 |
| B_BUY_BOUNDARY_START | 0 | 0 |

四组试例的 L2 数值和对应 L3 约束身份不同。任一使用原 PDF 式的求解、策略比较或表格，不能认证 V3.0.1 的二、三级；也不能只改标签后沿用。OTD 单项定义本身不受 BD 日期变更。以上六例的当前参考值明确按候选口径生成，仍有效作**静态**证书。本轮没有 18 项计划中的实际优化结果，因此没有历史求解结果被重新认证或作废。

独立提交 [BD 公式候选附页](BD_FORMULA_REVISION_CANDIDATE.md) 并在 [SHA-256 清单](V301_SHA256_MANIFEST.txt) 重新计算了 PDF、修订说明、前置审查、manifest、相关源码及新候选和证书的哈希。若人工同意后正式修订纸面和/或 Direct 实现，应新增版本化说明与真实实现，重新生成模型输入身份、调用/锁链及后续输出文件。若 manifest 改绑公式身份，**18 项**的调用摘要均需重建；不改绑则保持原 manifest 及已有摘要。若人工决定退回旧计数，一并重建参考证书、预测值和受影响的协议，尤其上述四个二级和三级任务。不得用改预期解决实现差异。

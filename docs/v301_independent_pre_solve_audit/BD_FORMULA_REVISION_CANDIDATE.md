# V3.0.1 BD 候选附页

状态为 `REVIEW_PROPOSAL_ONLY`。不替换原 V3.0 式 (20)，不更新冻结 manifest，也不产生求解授权。

保留原 $U^\omega_{o,t}$ 的日终余额含义。候选观察边界为最后日收盘之后的 $H$，日期 $0,\ldots,H-1$，订单截止日 $d_o$ 可正常交付。当日交付先减余额，随后计算日终欠量：

$$
U^\omega_{o,t}=D_o-\sum_{s=r_o}^{t} y^\omega_{o,s},\qquad
BD^\omega=\sum_o\sum_{t=d_o}^{H-1}\Delta_t U^\omega_{o,t}.
$$

对于每日 $\Delta_t=1$，一辆在 $s>d_o$ 交付的车贡献 $s-d_o$，一辆至 $H$ 未交贡献 $H-d_o$。另报 $\sum_o U^\omega_{o,H-1}$ 作为车数。订单到期日交付免积压。空追索不是零交付；需由 Direct 的独立不可行性证书处理。第一级 OTD、二级最坏 BD、三级准备成本依旧逐级锁定，后两层仍对同一情景追索同时施约束。

若人工采纳，应把此语义及源身份固定在新的实现、输入清单、结果表和稿件版本。不采用时保持两份口径身份及各自证书。 [偏差及再生成影响](BD_FORMULA_CONSISTENCY_AUDIT.md)

# 经济参数证据：当前BTO实际使用范围

本轮复读原始12表，并核对 `src/prefab_b1_p1/direct.py` 的 `cost`、`budget`、`exposure`。成本合同是 `FLOW_INCREMENTAL_NO_TERMINAL_VALUE`，不是末端库存总价值之和。

$$C(x)=\sum_{a,t\in PRE}(k_a+\pi_a\ell_a)q_{at}+\sum_{s,e}h_s\Delta_eJ_{se},\qquad C(x)\le B.$$

当前实际系数族为活动增量费用 `a.cost`、活动单位物料期间管道费用 `a.pipeline_cost`、节点库存期间费用 `s.holding_cost`；`budget` 是独立管理/研究输入。未启用缺货货币惩罚，不新增罚金参数。旧 `ALPHA/BETA` 只是相对费用设计别名，已降入P1；`LABOR23` 不是活动批次费用。

|概念|正确归属|来源复核与本轮判断|
|---|---|---|
|新增组件采购|PURCHASE活动每次取得时计一次|原XLSB无价格/货币/支付字段，NULL|
|专用总成价值|材料取得与增量加工累计账面价值|不能在已付组件费用上再收完整Pack价值|
|提前加工|PRODUCTION增量费用|不能用Pack价格减Cell价格直接代替|
|提前运输|TRANSPORT增量费用|缺质量、距离、装载与合同报价；NULL|
|节点持有|互斥物理状态库存×期间|不能与同一批物料在制/在途重复归属|
|在制/在途占资|对应活动的管道单位期间费用|若已有持有率含资金机会成本，必须先拆分；不能再重复加资本项|
|已有正常库存|风险揭示期初正常资源|已经发生的采购不再计新增准备支出；其使用也不自动变为新增采购|
|风险后运营|情景POST活动|当前准备费用表达式只累计PRE，不把风险后费用塞入风险前预算|

已有原件 `docs/phase22_b0_economic_cost_evidence/sources/ANL24.pdf` 及 `ANL22.pdf` 已复核。ANL24印刷p24/PDF27 Table15、Eq1使用2023年美元口径的25和50美元/工时作为工程成本模型的人工费及敏感性设定。它不是当前企业Pack单位加工费。印刷p36/PDF39 Table19包含材料、人工、折旧、管理、研发、融资、利润及保证等；不同总价格的差额不能视为单独加工费用。参见 [Argonne原件](https://publications.anl.gov/anlpubs/2024/01/187177.pdf)。

可以定义正的完整组件套组参考取得费 $a$，用 $k_a/a,h_s/a,\pi_a/a,B/a$ 保持同一单位；电池10/6/4套组不是单个Cell。归一化不产生原本缺失的价格比例。现无可迁移的完整BTO成本比区间，候选数字保持NULL；本轮0/1单位成本仅用于独立标识的合成算例，不是论文行业基准。

若原币种/价格年/物料单位无法统一，则不做混算。没有把美元/kWh换算成任意组件单价，没有虚构汇率、通胀调整或真实货币节省。ECONOMIC_PARAMETER_STATUS=BLOCK（真实案例）；透明参数化费用合同=CONDITIONAL。

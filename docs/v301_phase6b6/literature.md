# 命题级差异核验 · 2026-12-14

检索围绕 disruption inventory positioning / commonality rationing backorder / robust prepositioning lexicographic shortage / multi-cycle network design。目标是发现反向证据，不以关键词没有命中证明首创。以下标明实际可见的证据深度。

|来源与定位|已经覆盖|与本次命题的差别与保留意见|
|---|---|---|
|[Lücker, Chopra & Seifert, POM 2021 作者稿 p.15](https://openaccess.city.ac.uk/id/eprint/25072/1/Mitigating_product_shortages_vf_with_authors.pdf#page=16)，索引页节选，命题1式5–8及命题2|串联转换下上下游风险库存与备用能力联合确定；最优条件含中断与恢复率、持有和能力成本，另有低中断高恢复近似|“提前转化有价值”已有近邻。本文固定额外额度，以整数预算控制可形成数量，再锁OTD比较欠车日。所见命题未直接提供该预算区间；未逐页复核全文。|
|[Managing Multitier Inventory Networks with Expediting Under Normal and Disrupted Modes](https://doi.org/10.1287/msom.2023.0249)，在线正文定理1、2及§4|成本近似及分散库存优于集中的充分条件。定理2的Poisson零售商模型给出加急成本相对欠货成本和中断长度的门槛|位置条件并非空白。6B-5给出首运可达和库存覆盖下的服务等价；本轮SP最优两类库存均在T1，不能拿来宣称空间分散优势。|
|[Optimal and near-optimal control of a capacitated assemble-to-order system with component commonality and backordered demands](https://doi.org/10.1080/00207543.2024.2443496)，索引正文式16|共用件配给阈值及基库存水平已联结成本与能力|E5为互斥幸存产品的有限两阶段模型，不能将共享件或阈值本身作为创新。共同存活争用仍需联合流。|
|[Ford 缓解研究，IJPR 2022](https://doi.org/10.1080/00207543.2021.1975058)，摘要与引言|汽车低库存条件下选择供应中断缓解措施|行业应用已有。是否可由其模型直接导出相同三级差异 UNKNOWN。|
|[Jaoui 等，EJOR 2026](https://doi.org/10.1016/j.ejor.2025.09.008)，出版页摘要与结论节选|多周期不确定供应下的厂址、能力、供应商、运输方式与生产库存联动|本文固定网络；战略决策维度差异本身没有新颖性证明。完整退化关系 UNKNOWN。|

## 主动削弱创新主张

一旦已知一级只看n、二级只看m、单位成本线性有序，取整与剩余预算分配是初等推论。最坏值下的遮蔽也是有限最小值运算。三级求解、整数拆位及独立枚举属于验证手段。均不宜作为独立算法创新。

较有价值的候选问题是能否从多期物料可达性推导不同目标受不同轨迹约束的充分条件，再推导不牺牲一级服务的混合区间及其在风险集合扩张时消失的条件。删除二级时，SP低预算一级锁定后最低成本必选37R；保留二级时选7R+30I。加入T后，最坏延期只看总量，第三层恢复37R。该反事实给出了具体不同决策。比较的是同一固定库存向量在所有场景的服务前沿，不能将联合MILP非最坏轨迹的松弛解当作该前沿。

当前尚缺一般网络充分条件、最近邻全文约化及相同结论的系统排除。NOVELTY_UNKNOWN。

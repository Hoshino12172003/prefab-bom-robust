# 第二篇论文文献缺口与创新性系统审查 V1.0

**研究决定：有条件保留“可形成的库存形态—位置配置”作为主线。** 库存定位、延迟差异化、共享组件配给和中断恢复分别已有强证据，部分研究还已联合建模。本文最值得检验的差异是：在 **给定** 多产品 BOM 和网络上，当准备窗口、资源与路径限制了风险前实际可形成的库存时，企业在上游保留共享物料，和提前加工或前置总成，两种选择的最坏按期履约价值会在什么条件下改变。这个差异目前有受限结构推导和小例支撑，尚不足以确立一般原创性或投稿成熟度。

## A. 检索策略与证据口径

2026-12-12（中国标准时间）。检索采用六组主题词、种子精确题名与 DOI、出版社及作者公开稿复查、已读论文前后向引文追踪。窗口优先2020–2026年，向前追溯会直接否定广义新颖性主张的经典研究。对2026年已在线、卷期标为2027年的论文按在线年份纳入并标注。书目核对使用出版商、机构库、Crossref。按 DOI 去重，预印本和同一正式论文合为一条。主要聚焦 EJOR、TRE、M&SOM、MS、POM、OR、IJPE、IJPR、C&IE、Omega 等期刊。JOM 用于形态延迟与实证背景，AIChE Journal 用于一般拓扑反应式调度，Stochastic Systems 用于装配齐套和容量库存，数学优化期刊用于整数追索边界。

| 主题 | 组合查询及复查重点 | 关键纳入／反证 |
|---|---|---|
| A 多级库存定位 | multi-echelon inventory positioning × assembly/BOM/DAG，另检索 strategic safety stock placement/data-driven | Humair、Svoboda、Duc，分别检查阶段、安全库存和节点内物料身份 |
| B 共享与ATO | component commonality × capacitated/backordered/disruption，另检索 multi-product assemble-to-order | Akçay、Van Mieghem、Fang、ElHafsi，检查共享守恒和配给是何时、针对哪种不确定性 |
| C 韧性与准备 | inventory prepositioning × supply interruption/recovery/robust，另检索 production network design under supply uncertainty | DeCroix、Sawik、Simchi-Levi、Lücker、Jaoui、Zhao，区分实体准备与订货目标量 |
| D 形态与加工层级 | form postponement / prebuild / subassembly inventory / delayed differentiation × production-distribution/disruption | Ma、Lee–Tang、Su、Weskamp、Li，主动以“已联合形态与物流”为反证检索 |
| E 交互与池化 | stock complementarity × assembly/disruption/backup capacity，另检索 inventory substitution / component pooling | Lücker、Bollapragada、Meijer、Van Mieghem，区分库存—容量与两个库存权限的离散交互 |
| F 整数追索 | robust mixed-integer recourse × exact finite scenario generation / nested C&CG / threshold feasibility | Zeng–Zhao、Lefebvre 等、Wang–Zeng、Goerigk 等，区分精确分离、近似与模型族 |

纳入条件是至少直接关联库存定位、形态、共享、供应中断准备或整数求解中的一项，并能核验书目。纯风险预测、与研究决策无交集的订单路由、重复版本、非正式介绍和无法核验元数据的材料不列入书目。贴近性优先看决策变量和信息结构，其次是风险、网络及订单服务。核心矩阵为10篇，另外深读案例与最贴近的反例来源。一般参考单独列出。此为结构化定向审查，未使用可导出所有初检命中的订阅索引，因此不报告数据库全量命中数、PRISMA排除率或穷尽性。

证据等级：**M** = 核对原文模型/方法正文，可能是作者稿的相关节；**P** = 出版商预览、可见正文节录或同作者权威总结；**A** = 摘要与书目。DOI 通过不代表方程已读。表中对部分可读论文的未知项保留 U。引文是支持相应命题或模型要素的定位，引用的出版年份一般为卷期年。

仓库基线分支 `v2.5-phase1-numerical-certification`，HEAD `02143f46cab6e6a173a0f495e21b20d21311096f`。开始时已有 V2.5 两份文档、运行示例、data/model/source 三个模块和 test_v25.py 共7处跟踪修改，另有已有研究产物。研究定位采用 [V3.0 审查](V3.0_vs_B1R_V33_model_code_audit.md)、[候选公式与参数](V3.0_math_revision_and_parameter_sources.md)、[B1-R 受限理论](b1_r_structural_theory_development/structural_theory_research_report.md) 和 [PR25 的准入记录](https://github.com/Hoshino12172003/prefab-bom-robust/blob/485a75140a66f25a1c565abea17c9e66c8456d2e/docs/b1_r_joint_admission_audit/joint_admission_gate.json)。本报告只做证据核对与贡献定位。

## B. 核验书目

共 **39篇**独立期刊论文。01–10是核心矩阵，11–39为强对照、案例、机制或算法边界。主题字母对应 A 节六类文献。M/P/A 表示可核验内容的深度。表中单独标记 Online First 及其卷期情况，并在需要区分时注明在线年和卷期年。

| 编号 | 作者 | 论文 | 期刊及发表状态 | DOI | 证据／主题 | 纳入依据 |
|---|---|---|---|---|---|---|
| 01 | Gregory A. DeCroix | Inventory Management for an Assembly System Subject to Supply Disruptions | Management Science, 2013, 59(9), 2079–2092 | [10.1287/mnsc.1120.1660](https://doi.org/10.1287/mnsc.1120.1660) | A／AC | 一般装配结构及单终产品的供应与工艺中断 |
| 02 | David Simchi‐Levi · He Wang · Yehua Wei | Increasing Supply Chain Robustness through Process Flexibility and Inventory | Production and Operations Management, 2018, 27(8), 1476–1491 | [10.1111/poms.12887](https://doi.org/10.1111/poms.12887) | M／CE | 供应中断下的事前成品库存、服务约束与多产品能力竞争 |
| 03 | Florian Lücker · Sunil Chopra · Ralf W. Seifert | Mitigating Product Shortage Due to Disruptions in Multi‐Stage Supply Chains | Production and Operations Management, 2021, 30(4), 941–964 | [10.1111/poms.13286](https://doi.org/10.1111/poms.13286) | M／ACDE | 串联阶段库存、备用产能及受扰阶段 |
| 04 | Nguyen Trong Tri Duc · Jirachai Buddhakulsomsiri · Pham Duc Tai | A mathematical model for the integrated problem of production network design and inventory positioning | Computers &amp; Industrial Engineering, 2024, 191, 110170 | [10.1016/j.cie.2024.110170](https://doi.org/10.1016/j.cie.2024.110170) | P／AD | 多产品生产网络设计与保证服务库存定位 |
| 05 | Jianxin Fang · Mohsen Elhafsi | Optimal and near-optimal control of a capacitated assemble-to-order system with component commonality and backordered demands | International Journal of Production Research, 2025（2024在线）, 63(13), 4800–4819 | [10.1080/00207543.2024.2443496](https://doi.org/10.1080/00207543.2024.2443496) | M／BE | W型共享件、有限能力、随机需求及欠交配给 |
| 06 | Josef Svoboda · Stefan Minner | A data-driven approach for strategic inventory placement in multi-echelon supply networks | European Journal of Operational Research, 2026, 328(2), 446–459 | [10.1016/j.ejor.2025.06.022](https://doi.org/10.1016/j.ejor.2025.06.022) | P／A | 一般DAG上的需求特征与安全库存定位 |
| 07 | Yanyang Zhao · John R. Birge · Levi DeValve · Robert R. Inman | Managing Multitier Inventory Networks with Expediting Under Normal and Disrupted Modes | Manufacturing &amp; Service Operations Management, 2026, 28(6), 1804–1822 | [10.1287/msom.2023.0249](https://doi.org/10.1287/msom.2023.0249) | M／AC | 多级网络补货、供应中断、库存分配及加急 |
| 08 | Tadeusz Sawik | On the risk-averse selection of resilient multi-tier supply portfolio | Omega, 2021, 101, 102267 | [10.1016/j.omega.2020.102267](https://doi.org/10.1016/j.omega.2020.102267) | P／AC | 多级空间化供应组合、预置与调拨 |
| 09 | Nadia Jaoui · Walid Klibi · Nizar El Hachemi · Tarik Aouam · Michel Fender | Multi-cycle production network design under supply uncertainty | European Journal of Operational Research, 2026, 330(3), 816–837 | [10.1016/j.ejor.2025.09.008](https://doi.org/10.1016/j.ejor.2025.09.008) | P／AC | 多周期BOM生产网络的战略配置与情景后运营 |
| 10 | Shihua Ma · Wei Wang · Liming Liu | Commonality and postponement in multistage assembly systems | European Journal of Operational Research, 2002, 142(3), 523–538 | [10.1016/s0377-2217(01)00314-9](https://doi.org/10.1016/s0377-2217(01)00314-9) | P／ABDE | 多产品多阶段装配与通用性、延迟差异化 |
| 11 | Mathias Quetschlich · André Moetz · Boris Otto | Optimisation model for multi-item multi-echelon supply chains with nested multi-level products | European Journal of Operational Research, 2021, 290(1), 144–158 | [10.1016/j.ejor.2020.08.005](https://doi.org/10.1016/j.ejor.2020.08.005) | M／AB | 变体BOM、汽车案例、采购加工运输和履约的确定性模型 |
| 12 | Amir Qamar · Ben Clegg · John Bryson · Bohan Du | Risk mitigation, adaptability and sectoral resilience: Buffering in automotive supply chains prior & post disruption | Transportation Research Part E: Logistics and Transportation Review, 2025, 201, 104263 | [10.1016/j.tre.2025.104263](https://doi.org/10.1016/j.tre.2025.104263) | M／C | 汽车行业缓冲实证及层级异质性 |
| 13 | David Simchi-Levi · William Schmidt · Yehua Wei · Peter Yun Zhang · Keith Combs · Yao Ge · Oleg Gusikhin · Michael Sanders · Don Zhang | Identifying Risks and Mitigating Disruptions in the Automotive Supply Chain | Interfaces, 2015, 45(5), 375–390 | [10.1287/inte.2015.0804](https://doi.org/10.1287/inte.2015.0804) | M／C | Ford供应风险、影响量度与恢复时间 |
| 14 | Ece Sanci · Mark S. Daskin · Young-Chae Hong · Steve Roesch · Don Zhang | Mitigation strategies against supply disruption risk: a case study at the Ford Motor Company | International Journal of Production Research, 2022（2021在线）, 60(19), 5956–5976 | [10.1080/00207543.2021.1975058](https://doi.org/10.1080/00207543.2021.1975058) | P／CE | Ford风险缓解政策、中断情景和运营选择 |
| 15 | Stephen C. Graves · Sean P. Willems | Optimizing Strategic Safety Stock Placement in Supply Chains | Manufacturing &amp; Service Operations Management, 2000, 2(1), 68–83 | [10.1287/msom.2.1.68.23267](https://doi.org/10.1287/msom.2.1.68.23267) | P／A | 保证服务的战略安全库存定位 |
| 16 | Salal Humair · Sean P. Willems | TECHNICAL NOTE—Optimizing Strategic Safety Stock Placement in General Acyclic Networks | Operations Research, 2011, 59(3), 781–787 | [10.1287/opre.1100.0913](https://doi.org/10.1287/opre.1100.0913) | P／A | 一般有向无环网络的安全库存定位 |
| 17 | Stephen C. Graves · Sean P. Willems | Optimizing the Supply Chain Configuration for New Products | Management Science, 2005, 51(8), 1165–1180 | [10.1287/mnsc.1050.0367](https://doi.org/10.1287/mnsc.1050.0367) | P／AD | 新产品的网络阶段及选项与安全库存 |
| 18 | Yalçin Akçay · Susan H. Xu | Joint Inventory Replenishment and Component Allocation Optimization in an Assemble-to-Order System | Management Science, 2004, 50(1), 99–116 | [10.1287/mnsc.1030.0167](https://doi.org/10.1287/mnsc.1030.0167) | A／BE | ATO组件补货与跨产品分配的联合控制 |
| 19 | Jan A. Van Mieghem | Note—Commonality Strategies: Value Drivers and Equivalence with Flexible Capacity and Inventory Substitution | Management Science, 2004, 50(3), 419–424 | [10.1287/mnsc.1030.0197](https://doi.org/10.1287/mnsc.1030.0197) | M／BE | 组件通用性、柔性能力与库存替代 |
| 20 | Hau L. Lee · Christopher S. Tang | Modelling the Costs and Benefits of Delayed Product Differentiation | Management Science, 1997, 43(1), 40–53 | [10.1287/mnsc.43.1.40](https://doi.org/10.1287/mnsc.43.1.40) | P／BD | 延迟差异化的成本与收益 |
| 21 | Mohsen ElHafsi · Jianxin Fang · Essia Hamouda | A novel decomposition-based method for solving general-product structure assemble-to-order systems | European Journal of Operational Research, 2020, 286(1), 233–249 | [10.1016/j.ejor.2020.03.016](https://doi.org/10.1016/j.ejor.2020.03.016) | A／AB | 一般产品BOM的ATO分解策略 |
| 22 | Christian Almeder · Diego Klabjan · Renate Traxler · Bernardo Almada-Lobo | Lead time considerations for the multi-level capacitated lot-sizing problem | European Journal of Operational Research, 2015, 241(3), 727–738 | [10.1016/j.ejor.2014.09.030](https://doi.org/10.1016/j.ejor.2014.09.030) | M／AF | 多层批量生产的提前期与加工可用性 |
| 23 | Bo Zeng · Long Zhao | Solving two-stage robust optimization problems using a column-and-constraint generation method | Operations Research Letters, 2013, 41(5), 457–461 | [10.1016/j.orl.2013.05.003](https://doi.org/10.1016/j.orl.2013.05.003) | P／F | 原始列和约束生成框架与适用边界 |
| 24 | Henri Lefebvre · Martin Schmidt · Johannes Thürauf | Column generation in column-and-constraint generation for adjustable robust optimization with Interdiction-type linking Constraints | Mathematical Programming Computation, 2026, 18(2), 259–296 | [10.1007/s12532-025-00300-3](https://doi.org/10.1007/s12532-025-00300-3) | M／F | 部分整数追索问题的列生成强化与interdiction型联结 |
| 25 | Wei Wang · Bo Zeng | Computing two-stage robust optimization with mixed integer structures | Journal of Global Optimization, 2026, 95(2), 261–302 | [10.1007/s10898-026-01593-x](https://doi.org/10.1007/s10898-026-01593-x) | A／F | 带混合整数结构的两阶段鲁棒优化与算法边界 |
| 26 | Marc Goerigk · Dorothee Henke · Johannes Kager · Fabian Schäfer · Clemens Thielen | A fast approximate column-and-constraint generation method for two-stage robust mixed-integer programs | European Journal of Operational Research, 2026在线（2027卷期）, 336(1), 111–125 | [10.1016/j.ejor.2026.05.038](https://doi.org/10.1016/j.ejor.2026.05.038) | P／F | 两阶段鲁棒整数近似算法的边界对照 |
| 27 | Daniel Müllerklein · Pirmin Fontaine | Resilient transportation network design with disruption uncertainty and lead times | European Journal of Operational Research, 2025, 322(3), 827–840 | [10.1016/j.ejor.2024.11.021](https://doi.org/10.1016/j.ejor.2024.11.021) | P／C | 中断、运输提前期与韧性网络设计 |
| 28 | Junguang Zhang · Xi Wang · Estrella Díaz | Optimizing buffer management strategies for engineer-to-order project supply chains in uncertain environments | Computers &amp; Industrial Engineering, 2026, 214, 111870 | [10.1016/j.cie.2026.111870](https://doi.org/10.1016/j.cie.2026.111870) | P／CD | 按工程订单组织的供应链库存和时间缓冲 |
| 29 | Mingxing Li · Yan Hong · Wanshan Li · Qiang Yang · Ting Qu · Zhen He · George Q. Huang | Operationalizing advance-postponement for replenishment-assembly synchronization in VMI-ATO systems under demand-forecast evolution | Computers &amp; Industrial Engineering, 2026, 219, 112164 | [10.1016/j.cie.2026.112164](https://doi.org/10.1016/j.cie.2026.112164) | P／BD | VMI-ATO环境需求预测驱动的补货与装配先行／延迟 |
| 30 | Christian F. Durach · Yuri Peers · Yimin Wang · Tomas Repasky | Mitigating upstream disruptions: Effects of extended inventories in first‐ and second‐tier suppliers | Journal of Operations Management, 2024, 70(8), 1261–1285 | [10.1002/joom.1332](https://doi.org/10.1002/joom.1332) | M／CE | 上游中断、T1/T2库存与经验证的外部事件背景 |
| 31 | Daniel Müllerklein · Pirmin Fontaine | On product characteristics in multi-product two-echelon resilient network design | OR Spectrum, 2026（2025在线）, 48(4), 1257–1286 | [10.1007/s00291-025-00837-8](https://doi.org/10.1007/s00291-025-00837-8) | P／CE | 多投入单成品、运输扰动及风险缓解组合 |
| 32 | Tijn Fleuren · Yasemin Merzifonluoglu · Maarten Hendriks · Renata Sotirov | Integrated production and safety stock planning in high-tech manufacturing: a comparative study at ASML | Flexible Services and Manufacturing Journal, 2025 Online First | [10.1007/s10696-025-09634-5](https://doi.org/10.1007/s10696-025-09634-5) | A／AD | ASML高科技制造的安全库存及生产计划集成 |
| 33 | Jack C.P. Su · Yih‐Long Chang · Mark Ferguson | Evaluation of postponement structures to accommodate mass customization | Journal of Operations Management, 2005（2004在线）, 23(3-4), 305–318 | [10.1016/j.jom.2004.10.016](https://doi.org/10.1016/j.jom.2004.10.016) | P／BDE | 半成品留存、预制与大规模定制的形态对照 |
| 34 | Ramesh Bollapragada · Uday S. Rao · Jun Zhang | Managing Inventory and Supply Performance in Assembly Systems with Random Supply Capacity and Demand | Management Science, 2004, 50(12), 1729–1743 | [10.1287/mnsc.1040.0314](https://doi.org/10.1287/mnsc.1040.0314) | A／ABE | 随机能力/需求下的装配库存与服务 |
| 35 | Song Jiu · Chengjie Li · Shangqing Luo | Robust optimization of prepack-based inventory control and demand fulfillment for two-echelon e-commerce distribution networks | European Journal of Operational Research, 2026在线（2027卷期）, 337(2), 1036–1049 | [10.1016/j.ejor.2026.08.020](https://doi.org/10.1016/j.ejor.2026.08.020) | P／CF | 两级电商预包装、履约与鲁棒库存边界对照 |
| 36 | Christoph Weskamp · Achim Koberstein · Frank Schwartz · Leena Suhl · Stefan Voß | A two-stage stochastic programming approach for identifying optimal postponement strategies in supply chains with uncertain demand | Omega, 2019, 83, 123–138 | [10.1016/j.omega.2018.02.008](https://doi.org/10.1016/j.omega.2018.02.008) | P／AD | 两阶段随机模型联合形态延迟、物流延迟及库存 |
| 37 | Daniel Ovalle · Joshua L. Pulsipher · Yixin Ye · Kyle Harshbarger · Scott Bury · Carl D. Laird · Ignacio E. Grossmann | Optimal reactive operation of general topology supply chain and manufacturing networks under disruptions | AIChE Journal, 2025, 71(7), e18833 | [10.1002/aic.18833](https://doi.org/10.1002/aic.18833) | M／AC | 一般拓扑风险后采购加工运输，可作追索对照 |
| 38 | Daniele Giovanni Gioia · Edoardo Fadda · Paolo Brandimarte | Rolling horizon policies for multi-stage stochastic assemble-to-order problems | International Journal of Production Research, 2024（2023在线）, 62(14), 5108–5126 | [10.1080/00207543.2023.2283570](https://doi.org/10.1080/00207543.2023.2283570) | P／AB | 多阶段随机ATO的滚动策略与模型比较 |
| 39 | Mirjam S. Meijer · Dennis Schol · Willem van Jaarsveld · Maria Vlasiou · Bert Zwart | Optimization of Inventory and Capacity in Large-Scale Assembly Systems Using Extreme-Value Theory | Stochastic Systems, 2024, 14(2), 109–228 | [10.1287/stsy.2022.0014](https://doi.org/10.1287/stsy.2022.0014) | P／AE | 对称装配、齐套约束下库存和产能的渐近配置 |

另核对 Zhao 与 Zeng（2012）的整数追索技术报告，作为期刊书目之外的方法材料。对照它与2013年期刊文章的适用边界，保留为不同证据记录。 [作者技术报告](https://optimization-online.org/2012/01/3310/) · [期刊文章](https://doi.org/10.1016/j.orl.2013.05.003)

## C. 十篇核心论文的模型对比

<a id="c01"></a>

### C01 · Gregory A. DeCroix（2013）｜装配系统受扰库存

**证据 A。** 摘要直接界定单一终端产品、一般装配结构、组件供应商和部分（子）装配生产过程随机受扰。以系统归约和在给定条件下状态依赖梯级基库存策略为主。归约利用互补组件必须配套的物理条件，论文报告较长供应提前期在某些受扰系统中反而能改善成本。库存是各组件或装配阶段的策略量，包含层间互补性的强近邻。可确定这里没有多终端产品之间的共享配给。完整订货方程、备货形成日程、空间位置、恢复动态和原文数值数据尚未取得，不能给这些特征下否定结论。本文相对它的增量需要落实到多个产品竞争同一库存及其剩余生产、运输路径造成的期限差异。 [Management Science 59(9), 2079–2092，出版 DOI](https://doi.org/10.1287/mnsc.1120.1660) · [出版社摘要存档](https://ideas.repec.org/a/inm/ormnsc/v59y2013i9p2079-2092.html)

<a id="c02"></a>

### C02 · David Simchi-Levi、He Wang、Yehua Wei（2018）｜鲁棒服务、成品库存和工厂柔性

**证据 M。** 正文§2.1 SG 模型在扰动前选每个终产品的库存量，之后根据容量与需求分配合格工厂的产出并求丢失销售。服务保证与不确定集合均明确，§2.2讨论预算下生存时间，§3对照专用、链式、全柔性结构，GM 部分给企业场景分析。已有发现是不同柔性连接改变库存有效性和适当库存分配。核心供需结构是工厂到产品的资格与容量，成品库存按产品入账，产品竞争的是生产能力。本文固定资格网络和产品 BOM，关注同一物料在形成总成前后如何改变合格的服务用途，并把整数完整装车、到位时间与交期加入可行域。不能用鲁棒服务约束或有限预算作为对它的主要创新理由。 [POM 27(8)，出版商](https://doi.org/10.1111/poms.12887) · [作者正文，§2.1、§2.2、§3与GM案例](https://www.researchgate.net/publication/324911557_Increasing_Supply_Chain_Robustness_through_Process_Flexibility_and_Inventory)

<a id="c03"></a>

### C03 · Florian Lücker、Sunil Chopra、Ralf W. Seifert（2021）｜串联多阶段风险库存与备用产能

**证据 M。** 作者稿表1有各阶段 RMI、备用产能和持有、预留、使用费用。A.1–A.8 中包含风险发生时已知持续时间、指数持续、单次一阶段受扰、零供应提前期，以及无限正常产能的分析设定。产品在串联阶段转换，因此阶段库存同时体现加工形态和位置差异。两阶段和多阶段推导及§5–6实验表明下游持有即使更贵也能在一定条件下更合适，库存与备用能力的替代/互补结论随阶段而异。数值采用说明性参数，行业伙伴材料支持持续期分布的背景。本文把准备时间和装配齐套变成显式约束，区分同 SKU 换位置和转换 SKU，并引入一份库存对互斥产品用途的承诺代价。仅用“下游库存价值较高”不能区分二者。 [POM 30(4), 941–964](https://doi.org/10.1111/poms.13286) · [作者稿表1、假设和§§4–6](https://openaccess.city.ac.uk/id/eprint/25072/1/Mitigating_product_shortages_vf_with_authors.pdf)

<a id="c04"></a>

### C04 · Nguyen Trong Tri Duc、Jirachai Buddhakulsomsiri、Pham Duc Tai（2024）｜生产网络设计与安全库存定位

**证据 P。** 出版社导言/模型摘要给出单一来源约束、多产品、多期、多层网络、BOM 与安全库存可在网络合法位置持有，基于保证服务法联合确定网络设计与库存定位，非线性项改写为 MILP。选址、供应网络配置与安全库存耦合已有，故“在多产品 BOM 上联合库存与网络”不能作为差异。读到的证据支持其定位以服务时限、净补货时长和库存费用为逻辑，尚不能检查逐活动的准备轨迹、风险后调度、共享投入聚合、实例是怎样生成。最优性/性能数字、数据规模、各层变量整数性保留 U。对本文的强对照应固定其网络并保留安全库存的节点与SKU选择，再与形成约束下的实际可执行路线比对。 [C&IE 191, 110170，出版社](https://www.sciencedirect.com/science/article/pii/S0360835224002912) · [SSRN作者稿线索](https://doi.org/10.2139/ssrn.4516180)

<a id="c05"></a>

### C05 · Jianxin Fang、Mohsen Elhafsi（2025卷期，2024在线）｜W型共享组件、产能和欠交配给

**证据 M。** §3的W型两产品、通用组件和各自专用组件模型，状态包括组件库存、生产状态、两产品欠交。随机需求到达、生产持续时间采用指数设定。控制包括何时启动组件生产、何时满足/保留积压和怎样配给通用件。无限期 MDP、Bellman 方程、值迭代和备货/配给阈值。§6比较启发式的数值实例，§7总结在其假设下可用时优先满足欠交成本较高产品及状态依赖阈值。这直接覆盖“共享池允许跨产品重分配，也会产生竞争”。它的需求揭示和状态控制不同于预定供应中断轨迹下的全信息两阶段准备，本文第二贡献应以补充“当风险压缩剩余转换资源时，预加工如何改变灵活配给的价值”为准。 [IJPR 63(13), 4800–4819，§§3–7](https://www.tandfonline.com/doi/full/10.1080/00207543.2024.2443496)

<a id="c06"></a>

### C06 · Josef Svoboda、Stefan Minner（2026卷期）｜一般有向无环网络中的数据驱动定位

**证据 P。** 出版/学校记录及学位论文相关章节介绍把需求预测特征纳入一般有向无环网络的多期多级安全库存规划。数据含 Willems 的真实网络结构，发表摘要报告纳入特征平均降低样本外运营成本，效果随需求波动与网络特征而异。决策是阶段库存及保证服务体系的定位，证据支持 DAG 定位已成熟。DAG在这里首先是阶段依赖网络，不能直接推断变体 BOM 中共享料向多个专用SKU的同时竞争。本文的相邻替代问题是做供应轨迹压力试验而非用需求特征估计库存。对活动是否逐批形成、共享系数、整数追索等主文方程未充分核对，保留 U。 [EJOR 328(2), 446–459，出版商](https://www.sciencedirect.com/science/article/pii/S0377221725004941) · [TUM书目与摘要](https://portal.fis.tum.de/en/publications/a-data-driven-approach-for-strategic-inventory-placement-in-multi/) · [TUM学位论文，相关研究章节及附录A条目](https://mediatum.ub.tum.de/doc/1831716/1831716.pdf)

<a id="c07"></a>

### C07 · Yanyang Zhao、John R. Birge、Levi DeValve、Robert R. Inman（2026）｜多级网络中断与加急

**证据 M。** §2定义仓库到多个零售节点的配送基模、供应中断模式、随机需求、库存/在途及欠交递推式(2)–(4)。§§3.1–3.2用随机规划下界构造梯级基库存和分配策略，正常补货、库存分配和加急在运行中调整。基础模型单件型识别可对应实际多零件服务网络的逐件模型，实际合作伙伴的多零件并不证明模型联合BOM装配。对照内容是库存放哪、放多少、跨状态如何调拨以及积压，论文检验策略相对简单基库存方案的效果。这里配送流不做组件变形，缺的是按期交付前将几种互补组件加工成同一车辆的联动。正式出版记录为 M&SOM 28(6), 1804–1822。 [INFORMS全文§§2–3与数值/应用节](https://pubsonline.informs.org/doi/10.1287/msom.2023.0249)

<a id="c08"></a>

### C08 · Tadeusz Sawik（2021）｜空间化多级供应组合、预置与风险后调拨

**证据 P。** 出版社模型介绍和结论片段明确涵盖多级地理分布供应组合、风险缓解库存预置、风险后恢复供应和横向调拨，使用条件成本/服务风险度量和内嵌网络流的情景随机 MIP。事前选择零件供应与成品装配组合，并按零件预置库存。事后为受扰情景选择恢复供应、成品恢复装配和零件调拨，并分配预置库存。论文摘要给出了不足交付惩罚达到什么条件时适合预置或选用恢复工厂的定性发现。可见算例介绍属例示，真实来源比例与实例尺寸需正文确认。尚无法核对逐层转换系数、库存可否通过显式PRE采购加工与运输共同形成、BOM是否存在跨产品共用及动态容量，以及哪些追索变量具有整数性。本文若只声称在多个位置预置库存和调整运输，会与它高度重合。此为需要首先取得模型方程的强竞争对手。 [Omega 101, 102267，Publisher Preview](https://www.sciencedirect.com/science/article/abs/pii/S0305048319306723)

<a id="c09"></a>

### C09 · Nadia Jaoui、Walid Klibi、Nizar El Hachemi、Tarik Aouam、Michel Fender（2026卷期）｜生产网络、多周期和供应不确定

**证据 P。** 出版页摘要、方法导言与结论片段分别说明生产地点和容量、供应商、运输方式及规模等战略决策，以及运输流、依据 BOM 的生产量和库存等战术决策。供应、生产、运输能力不确定。§4先给多阶段随机规划和情景树，§5用多周期两阶段模型近似并给出部分 Benders，§6以 OCP 网络相关产品作基线进行计算对照。出版记录 EJOR 330(3), 816–837。直接反证“已有模型只允许任一环节不确定、不同层不能统一追索”等宽口径主张。可见片段仍不足以确定订单双时点、风险前单独保护轨迹、共享组件范围及追索整数性，不从 Benders 名称倒推。最关键的反事实是固定其战略变量后，是否仍存在有限窗口中共享/专用库存形成和对应的服务门槛，可否在不改变其模型的情况下复现本文机制。 [EJOR 出版商](https://www.sciencedirect.com/science/article/pii/S0377221725007258)

<a id="c10"></a>

### C10 · Shihua Ma、Wei Wang、Liming Liu（2002）｜多产品、多阶段、共享与加工延迟

**证据 P。** 出版社§2–§5可见内容和摘要给出随机需求、多产品多期多阶段装配网络，比较在哪一阶段引入通用性或延后差异化并根据目标填充率求库存点基库存。组件高可用假设用于阶段解耦并导出闭式值。它已经把部件形态、加工级别、库存与共享联起来。全文方程和算例范围仍需补齐，正式稿不应根据摘要判断其未包含任一细分变量。本文的新增问题可表述为：把共享关系和网络设为给定、由物理准备作业形成不同形态，再按具体供应与加工中断考察剩余路径和最坏期限服务。 [EJOR 142(3), 523–538，模型节预览](https://www.sciencedirect.com/science/article/pii/S0377221701003149)

### 矩阵之外的必要强对照

- **Quetschlich、Moetz、Otto（2021），M。** 先确定合法物料流、直接BOM及多级转换，联合计划库存、加工和运输，式(2)–(4)与§4案例追踪产能、物料平衡、源初始库存、历史发运和汽车配置。真实业务基础加仿真补全的公开汽车结构可复现。它适合作为数据和确定性物理基准，正文主对照是稳健性及准备窗口形成约束的作用。 [原文§§3–4](https://www.researchgate.net/publication/343539617_Optimisation_model_for_multi-item_multi-echelon_supply_chains_with_nested_multi-level_products) · [出版 DOI](https://doi.org/10.1016/j.ejor.2020.08.005) · [数据源](https://doi.org/10.17632/pr3sdy5vp3.1)
- **Qamar、Clegg、Bryson、Du（2025），M。** TRE 201, 104263。英国汽车供应链不同级别缓冲实践，2015年的140家调查及2024年访谈，采用多项逻辑回归和质性分析。库存缓冲的一些行业差异并未达统计显著，文章还分析产能等缓冲和恢复语境。用于汽车研究动机、层级异质性及限制说明。研究以企业缓冲实践为对象，其设计不能替代SKU直接BOM、库存形成成本或中断恢复曲线。 [Aston原文，方法、结果及结论](https://publications.aston.ac.uk/id/eprint/48313/1/Risk_mitigation_adaptability_and_sectoral_resilience_-_Buffering_in_automotive_supply_chains_prior_post_disruption.pdf) · [出版 DOI](https://doi.org/10.1016/j.tre.2025.104263)
- **Weskamp、Koberstein、Schwartz、Suhl、Voß（2019），P。** Omega 83的模型讨论、式(6)–(19)定位、§6求解与敏感性节摘要显示，两阶段随机MILP联合形态延迟和物流延迟，考虑生产设置、跨期库存、交付和运输、lead及短缺，面向随机需求并以服装案例展示，比较标准MILP、并行嵌套Benders及SAA。它削弱“第一次联合形态、物流与库存”的说法。关键比较是将需求情景换为资源中断后，预形成窗口、不可替代BOM和最坏按期服务能否引出原框架中缺失的保护阈值。 [Omega出版社模型与算例预览](https://www.sciencedirect.com/science/article/pii/S0305048318301646)
- **Ovalle 等（2025），M。** 一般拓扑下风险后采购、生产、运输与库存的多期MILP，化工行业案例检验与多种中断。反应式模型共同作业的时间和空间约束已经存在，可作下游追索结构对照。本文需要以风险前可形成库存集合和固定网络下的预配置政策体现增量。 [作者公开全文](https://egon.cheme.cmu.edu/Papers/Ovalle_SupplyChainDisruptions_Final.pdf) · [AIChE Journal出版商](https://doi.org/10.1002/aic.18833)
- **Li 等（2026），P。** VMI-ATO 场景中，依据需求预测的演进协同提前或推迟补货与装配，出版社以Dell制造场景为动机。应比较预先改变加工状态和事中调度的证据。其信息驱动是需求预测，不可将该证据解读为供应中断下的保交付阈值。 [C&IE 219, 112164，机构摘要](https://research.polyu.edu.hk/en/publications/operationalizing-advance-postponement-for-replenishment-assembly-/)

## D. 核心研究差异矩阵

**Y** 明确研究，**P** 对应较宽意义的近似机制或限定特例，**N** 有模型范围证据表明未研究，**U** 当前证据不足。每列的 Y/P 由链接到的 C 节所列方程、摘要或章节支持。P 的定义依行而定，不能据 P 计整数追索认证或推断隐含变量。对无法全面读到模型的论文，N仅用于正文摘要明确规定相斥范围的项目。

| 要素 | [C01](#c01) | [C02](#c02) | [C03](#c03) | [C04](#c04) | [C05](#c05) | [C06](#c06) | [C07](#c07) | [C08](#c08) | [C09](#c09) | [C10](#c10) | 本文拟解决的问题 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 多终端产品 | N | Y | N | Y | Y | U | N | Y | U | Y | 同时承诺多个配置的整车订单 |
| 多层BOM转换 | Y | N | P | P | N | U | N | U | P | Y | 直接BOM、一般DAG、时间可达 |
| 跨产品共享组件 | N | N | N | U | Y | U | N | U | U | Y | 明确哪些料真实可用于两个产品及剩余路径 |
| 事前库存准备 | P | Y | Y | P | P | P | P | Y | P | P | 一段有限窗口内真实形成 |
| 不同加工形态库存 | P | N | Y | P | P | U | N | U | P | Y | 共享散件、共享模块与专用总成可并存 |
| 库存物理位置 | P | N | P | Y | N | Y | Y | Y | P | P | SKU与物理地点分别索引、合法资格约束 |
| 风险前采购决策 | P | U | U | U | P | U | P | U | P | U | 到货可用前受提前期约束 |
| 风险前提前加工 | U | N | P | U | P | U | N | U | P | P | 按直接配方与PRE占用形成 |
| 风险前运输前置 | U | N | U | U | N | U | P | U | P | U | 同SKU的可行发运与到达 |
| 供应/资源中断 | Y | Y | Y | U | N | N | Y | Y | Y | N | 事先定义供应、加工、运输资源轨迹 |
| 持续期及恢复 | U | P | Y | U | N | N | Y | P | U | N | 逐期剩余能力含恢复过渡 |
| 风险后共享组件重新分配 | N | N | N | U | P | U | N | U | U | U | 同一保护来源、同一政策下按供应轨迹分配 |
| 风险后加工调整 | P | Y | P | U | P | U | N | U | Y | U | 固定保护政策后加工、装配与运输联动 |
| 订单BOM齐套 | P | N | P | P | Y | U | N | U | P | P | 合法材料、地点、释放期与截止期共同满足 |
| 整数追索 | U | N | N | U | P | U | N | U | U | U | 每情景整车整数及实际批次约束 |
| 最坏情景鲁棒集合 | N | Y | N | U | N | N | N | N | N | N | 固定有限情景，两阶段全轨迹揭示 |
| 形态互补与替代 | P | P | P | U | P | U | N | U | U | P | 同条件下限制作业权限的二阶服务差分 |

解释容易误读的格子。C03的阶段产物转换是串联特例，其“互补”主要指库存—备用产能。C02库存量与工厂柔性存在交互，工厂产能竞争不等同共享BOM组件竞争。C05的 P 表示日常需求到来下的生产、配给及离散库存动态，不是供应情景下的整数鲁棒Oracle。C07 常规补货、提前配置基库存及加急配送均存在，基模是同一物料在多个节点分配。C08 的多终端产品对应其受扰条件下的成品订单与初始／恢复装配组合。C04和C09的 P 表示 BOM产销/安全库存和战术流由正文片段支持，形态—位置资格、工序提前完成及跨产品共享的完整数学细节仍未核实。C06的 N 仅针对已读需求特征安全库存模型中不作为研究风险的资源中断。

## E. 三项候选创新的强弱

| 候选 | 新颖性 | 已有实质重合 | 保留条件、数据与验证难度 | 建议 |
|---|---|---|---|---|
| 1. 可形成的库存形态、数量和位置联合配置 | **中，优先权待定** | Ma、Su、Weskamp 已涉及形态和延迟，Duc 已联合 BOM 库存定位与生产网络，Sawik 已有多级预置和恢复，Jaoui 已有BOM生产库存与供给不确定。 | 固定同一 BOM 和网络，明确展示静态可选库存状态因预算、PRE加工/运输和投入上限而不可形成，或同预算下切换真实可形成形态/位置会改变服务。原汽车支持部分形成链。起始释放、准备配额和经济边界缺失，算例须先做合成可证小例，再做可追溯半实证。难度高。 | **主贡献**。按“物理形成约束改变可行决策和结论”表述。 |
| 2. 共享灵活性与有限转换/齐套竞争 | **中偏低，受限命题尚不确定** | ATO、Van Mieghem 和 Ma 已阐明共享、竞争和用途锁定。DeCroix、Lücker及Meijer已有供应不足、齐套或容量与库存间作用。 | 同一完整PRE政策下比较固定用途与适应分配，再比较分别重优化。界定风险后残余转换、运输、共用件和交期阈值；给出增益为0及风险排序被截断的反例。底层通用件转多种专用总成的机制需显式合成，原汽车只核实跨配置直接共享。难度高，但最可能产生可推广机制。 | **第二贡献候选**。需超出一般配额包含结论，定理不能直接外推。 |
| 3. 跨加工层级库存互补／替代 | **低，条件化识别具应用价值** | 多阶段RMI/备用能力关系、装配配套、库存替代和延迟差异化均已有，交叉差分是标准度量。 | 沿用统一服务函数与固定预算，增加“仅开放指定终端保护形态”的反事实。分辨物理齐套、共同容量和最坏情景切换。若获得与已有理论不同的可证条件再升级。可做合成比较，缺成套实际成本及形成约束。难度中高，复杂度随组合上升。 | **并入机制验证**，无需独立第三项理论创新。 |

把模型候选的差异与已建立证据分开。现有受限子例给出达到目标服务 $v$ 所需最少预成总成 $k_{\min}=\max\{0,v-H,2(v-d)_+\}$，其中 $H$ 为该子例风险后有效转换能力，$d$ 为对称单品需求，成立还要求单位转换、无下游前置、配套和运力足够到目标、费用合同与准备窗口口径匹配。它说明“所需预加工量有截断门槛”。它无法说明一般网络都应提前加工，也未证明严格风险身份翻转引起最优位置切换。简化算例中有位置最优集合切换的确证，但两种最优配置的风险可能并列。PR25亦记录这组命题不直接适用于其三个广义机制基线。 [受限T1证明](b1_r_structural_theory_development/t1_flexibility_commitment_theory.md) · [受限位置切换证据](b1_r_structural_theory_development/integrated_decision_mechanism.md) · [PR25准入决定](https://github.com/Hoshino12172003/prefab-bom-robust/blob/485a75140a66f25a1c565abea17c9e66c8456d2e/docs/b1_r_joint_admission_audit/joint_admission_gate.json)

## F. 聚焦后可检验的研究缺口

最有希望的一个缺口是**风险前库存的物理形成能力如何改变风险后共享用途与绕过受扰工序之间的权衡，并由此改变有限交期下的最优配置**。它有两个可推翻的要求。第一，完整形成模型要能排除一项静态选库存模型允许的方案，并给出受阻的是哪个准备窗、直接配方或资源。第二，控制原资源后要展示同一网络的不同合法政策之间何时发生最坏服务差异，或者在哪些情况下共同齐套瓶颈使差异归零。若在相同准备域、成本和风险下，相关已有模型固定场址后能复现这两个问题，模型贡献降为应用迁移。

对核心问题的直接回答如下。

1. 多产品、多级BOM、供应中断和库存决策已有高度接近的组合，尤其 Jaoui、Sawik。随机需求下共享、加工阶段和库存更已联合研究。现有可读证据不足以确认已有文献是否完整覆盖本文特指的PRE成形、非预见多产品用途、实际轨迹和三层期限目标的同一合同，也不足以证明不存在。
2. 在不同加工状态配置库存已被研究。Lücker 的阶段品、Ma 的阶段差异化和 Su 的通用半成品等对照已足以反驳宽泛主张。库存形态仍值得作为核心，因为可将其与物理位置独立干预并加入到位条件。
3. Weskamp 已联合研究形态延迟、生产、物流和跨期库存。Duc 也联合网络和库存位置。应比较具体的形成可行域与风险追索，不再把“联立四类变量”当贡献。
4. Fang、Akçay、Van Mieghem 已研究共享资源与产品配给，Simchi-Levi 已处理产品竞争工厂能力和鲁棒保障。本文可加的是在可形成库存中使用同一份共享料，在不同残余工序与BOM约束下比较真实服务空间。
5. 组装配套及阶段库存替代有长期理论，Lücker 又给库存与备用容量的受扰结论。本文只在证明一类可解释的条件效应后主张增量；正负样本都保留。
6. 与 DeCroix 的区别是多产品跨用途，和 Simchi-Levi 的区别是投入型BOM及库存形成，和 Lücker 的区别是互斥去向、期限与准备资源，和 Fang 的区别是事前承诺与供应轨迹，和 Duc 的区别是固定网络内实体形成与适应追索。Sawik、Jaoui、Weskamp 仍须逐决策映射才能判断最接近的同构程度。
7. 论文可以形成两项候选科学贡献，辅以可复现检验。现阶段还缺 V3.0 修订规格、完整三层小例与证书、同数据的强基线，以及关键近邻方程核对，因此投稿成熟度仍不足。

**最小辨识设计。** 在完全相同的准备/追索规则、订单、成本、风险集合上，先比较实际可形成的单形态准备和联合准备，再比较固定完整物理政策下准备组件的固定用途/适应用途；另用各自重优化估计总体决策价值。形态切换以同节点不同SKU比较，位置切换以同SKU不同节点比较，只使用这两对都可达的共同子域，无法配对的结果归于“位置与形态联动”。将同预算下的可行域投影和服务结果分开报告。设 $V(S)$ 为终端准备权限 $S$ 下重新优化的最坏按期车辆数，检查 $\Delta_{ij}(S)=V(S+i+j)-V(S+i)-V(S+j)+V(S)$。若只有值区间，组合正项下界减负项上界给交互下界，反方向给上界，跨零列为未定。比较单情景与完整鲁棒集，以区分物料互补和最坏情景切换。相同按期服务时报告延期差异，保持独立目标口径。 [已审查的V3.0公式和数据边界](V3.0_vs_B1R_V33_model_code_audit.md)

## G. 论文定位和双语初稿

**Title**  
*Forming and Positioning Protective Inventory in Multi-Product BOM Networks under Supply Disruptions*

**中文标题**  
供应中断下多产品 BOM 网络的保护库存形成与位置配置

**Research question**  
When preparation time, resources, and budget limit the stocks that can be formed in a fixed multi-product BOM network, under what disruption and due-date conditions should a firm retain shared components, preassemble modules, or position dedicated assemblies downstream?

**研究问题**  
给定多产品 BOM 供应网络，当时间、资源与预算限制了事前可形成的库存时，企业应在怎样的中断和交期条件下保留共享组件、提前加工模块，或将专用总成前置到下游？

**Introduction — Research gap**  
Strategic safety-stock placement identifies where to hold inventory in multi-echelon networks, and postponement models examine when to differentiate common items. Disruption models further show how stock placement, reserve capacity, and process flexibility protect service. Together, these streams motivate a decision that deserves separate evaluation: which stocks a firm can actually form before a disruption, and which order commitments those stocks can still cover after specific processing or transport resources are impaired. We examine this decision in a fixed multi-product bill-of-materials network. We distinguish the material state of a buffer from its physical location and trace how feasible preparation activities change the work that remains before an order can be delivered. [Humair and Willems](https://doi.org/10.1287/opre.1100.0913) · [Ma et al.](https://doi.org/10.1016/S0377-2217(01)00314-9) · [Weskamp et al.](https://doi.org/10.1016/j.omega.2018.02.008) · [Lücker et al.](https://doi.org/10.1111/poms.13286) · [Simchi-Levi et al.](https://doi.org/10.1111/poms.12887)

**引言——研究缺口**  
多级安全库存定位研究回答库存应放在哪里，延迟差异化研究解释共享物料何时应转成专用产品。中断研究进一步揭示了库存、备用产能和生产柔性对服务保障的作用。这些成果引出了一个需要单独检验的决策问题：在风险发生前，哪些库存方案能在有限时间和资源下真正形成？在特定加工或运输资源受损后，这些库存又能保障哪些订单按期交付？本文在固定多产品物料清单网络上研究这一问题，分别描述缓冲的物料形态和物理位置，并追踪准备活动如何改变完成订单前仍需执行的作业。 [多级定位](https://doi.org/10.1287/opre.1100.0913) · [多级装配共享与延迟](https://doi.org/10.1016/S0377-2217(01)00314-9) · [联合形态与物流延迟](https://doi.org/10.1016/j.omega.2018.02.008) · [中断库存及备用能力](https://doi.org/10.1111/poms.13286)

**Three proposed contributions — use completed tense only after validation**

1. We formulate a two-stage robust model that links procurement, conversion, and transportation before disruption to the stock states attainable at disruption onset in a fixed multi-product BOM network. The model ranks worst-case on-time service, worst-case backlog-days conditional on that service guarantee, and preparation cost in lexicographic order.
2. We characterize, for a specified assembly structure, how preparation limits and remaining conversion and kit resources affect the value of retaining common components relative to preassembly. The analysis compares a fixed physical policy under adaptive and committed component use and identifies conditions under which common bottlenecks erase the service difference.
3. We design controlled comparisons to assess when inventory forms provide complementary protection and when their apparent interaction comes from resource competition or a change in the worst-case scenario. We link these comparisons to reproducible finite scenarios and distinguish evidence from the public automotive network from results for designed shared-component instances.

**拟议贡献中文对应**

1. 建立固定多产品 BOM 网络上的两阶段鲁棒模型，将风险前采购、转换和运输与风险揭示时能实际形成的库存状态相联系。按最坏按期服务、在该服务保证下的最坏延期积压车辆日、准备成本进行词典序优化。
2. 在明确的装配结构下，刻画准备限制及风险后转换、齐套资源如何改变保留共享组件相对于提前加工的价值。对同一物理库存政策比较适应用途与事前用途承诺，并识别共同瓶颈何时消除服务差异。
3. 设计控制条件一致的对照，检验库存形态何时产生互补防护，何时观察到的交互来自资源竞争或最坏情景切换。将对照映射到可复现的有限情景，分别呈现公开汽车网络证据与人工设计的共享组件案例。

第三条是证据和管理分析贡献。预期的“刻画”“识别”只在相应证明、反例与同预算验证完成后可改为已证结论。一般风险池化、BOM 守恒、DAG、库存定位、词典序、Direct与有限情景生成属于基础方法，不能独立列为原创。 [Fang 与 Elhafsi](https://doi.org/10.1080/00207543.2024.2443496) · [Duc 等](https://doi.org/10.1016/j.cie.2024.110170) · [Zeng 与 Zhao](https://doi.org/10.1016/j.orl.2013.05.003)

## H. 期刊适配

下表是结合已发近邻论文得到的投稿定位判断，不将模型规模、实际企业数据或新增算法描述为期刊的统一硬门槛。

| 期刊 | 主题与潜在定位 | 理论/算法证据 | 数据、当前短板与达到可投的工作 |
|---|---|---|---|
| Transportation Research Part E | **高**。物流联动、库存位置和时窗下的运作韧性，与汽车运输中断有直接联系。 | 给可解释的触发阈值、对照与稳健性即可形成方向。算法可以是可靠工具，需证书和可重复性。 | 用原网络验证物理位置及运输提前期，有明示假设的多产品共享机制案例补足原数据结构。最欠同预算的运输与库存机制对照和有据可查的风险参数。 [同刊汽车缓冲研究](https://doi.org/10.1016/j.tre.2025.104263) |
| European Journal of Operational Research | **高**。一般运筹、生产网络和鲁棒建模都贴合，但最接近Jaoui、Svoboda与近年 C&CG 论文。 | 需明显超越模型组合。可由受限结构定理及一般化的证据，或有证明的结构强化和公平基线对照承担。 | 需公开可重现实例、三层Direct与分解精确性、负例和规模结构。当前参数化结果、原汽车准入和方法增量均未闭合。 [同刊生产网络](https://doi.org/10.1016/j.ejor.2025.09.008) · [同刊库存定位](https://doi.org/10.1016/j.ejor.2025.06.022) |
| Computers & Industrial Engineering | **高**。物理准备模型、可执行备货计划和可扩展计算的工程论文路线。 | 重视可验证模型、基线及综合计算。即使无一般定理，也须显示模型新增约束会实质改变可行性或服务。 | 原始汽车开放数据是优势。需严格对照 Duc、Li，解释固定网络和资源级胁迫差异，报告可复现的代码、配置与完整失败状态。 [同刊Duc](https://doi.org/10.1016/j.cie.2024.110170) · [同刊Li](https://doi.org/10.1016/j.cie.2026.112164) |
| Production and Operations Management | **高但增量要求强**。库存风险、过程柔性和准备规则为其运营决策主题。 | 优先以有业务解释、可迁移且稳健的阈值/结构性质同 Lücker、Simchi-Levi 对话。仅规模或MILP拼接较弱。 | 需要稳健管理规律与反例、充分说明企业适用条件和数据外推边界。当前只可诚实定位为受限机制候选。 [期刊宗旨](https://www.sagepub.com/shop/subscribe-to-a-journal/production-and-operations-management-203853) · [同刊Lücker](https://doi.org/10.1111/poms.13286) |
| Manufacturing & Service Operations Management | **中高**。跨节点库存、抢修后履约及供应侧容量贴合。 | 应争取有结构的决策规则、可信反事实或严谨方法结果，数值加速必须能解释为什么。 | Zhao等展示了工业网络与运营策略并联的证据标准。本文需要加深供应方/生产方约束实证和可执行决策价值；现有公开汽车案例表能复现结构，校准不足。 [投稿说明](https://pubsonline.informs.org/page/msom/submission-guidelines) · [同刊Zhao等](https://doi.org/10.1287/msom.2023.0249) |

若先形成可信的运输、时间和库存形态机制对照，TRE 是自然目标。若优势主要在工程建模及可复现计算，C&IE更直接，前提是说明与Duc和Li的差异。若形成结构定理及证据强的算法结果，EJOR更相称。若主要进展是具普适性的运营阈值和工业证据，再把POM、M&SOM作为目标。

## I. 未关闭的创新性风险

| 严重度 | 问题 | 关闭证据及失败时的处理 |
|---|---|---|
| 高 | C01/C04/C06/C08/C09/C10与Weskamp 还存在不同程度的全文方程缺口 | 优先取得 Sawik、Jaoui、Duc、Weskamp 的合法主文/附录核对形成、转换和 recourse 变量，再查 DeCroix、Ma 的结论域。若固定网络后同构，降级模型创新或换成更窄的可证条件。 |
| 高 | 静态层级和物理库存形态混淆，可能使“联合”只变成重新标注 | 用同SKU多位置及同位置多形态的成对反事实检验；无法做这两类对照时如实写成联动效应。 |
| 高 | 原汽车案例不足以验证底层G→不同专用总成的机制 | 公开数据只用于能够追溯的机制，不强行加五层或虚构共享。合成机制数据标明范围，真实释放、准备成本、仓储和净准备余量继续缺证。 |
| 高 | 子类条件不能推一般网络，风险身份切换与最优政策切换容易混报 | 保留同预算下的最优政策集合及其范围、平局与零增益。先验证期限/资源阈值的可反驳条件，无法推广时标为结构性特例。 |
| 高 | 将整数追索或算法模板写成新算法 | 对照 ORL 2013、整数追索技术报告、MPC26、Wang/Zeng 和 Goerigk 等。有限情景、完整块与逐场景联合阈值可组成精确模板，通用算法创新仍需独立有效性证据。不能用LP对偶冒充整数最优性，也不能拼接来自不同追索方案的两个达标标量。 [整数追索作者技术报告](https://optimization-online.org/2012/01/3310/) · [V3.3已有联合阈值实现与说明](https://github.com/Hoshino12172003/prefab-bom-robust/blob/c9f4c1fb94d885e520951773e4a2a5e87a35fc45/docs/v33_gate4_valid_bound_ccg.md) |
| 中 | 仅用少量事件或样本后选择参数 | 确立可追溯事件资产、持续/恢复、代表性场景和窗口，报告敏感性及负结果。冻结Gamma语义，场景间的并列继续保留。 |

## J. 下一阶段保留与暂缓

| 决策 | 机制与理由 |
|---|---|
| 保留 | 固定给定网络、一般DAG直接BOM与资格、合法状态形成、完整PRE政策、共享组件整数齐套、完整轨迹揭示、最坏按期服务和条件积压、最低准备费用。通过特例验证，保留B1-R、V3.3旧口径的回归地位。 |
| 优先研究 | 先关闭启动可用、风险时点、订单分配、BD时间边界；形成2–3产品机制例以及两个基线（静态定位放宽、同一完整PRE固定用途）。采用全场景Direct作正确性对照。只对具有严格比较条件的阈值提出定理。 |
| 次级分析 | 符号明确且有可靠界的交互、有限信息敏感性、实际风险位置覆盖。按需要加入，避免用指标数量替代理论。 |
| 暂缓 | 任意增加层数、生产网络拓扑设计、公共预算/公平、主目标后悔、广泛Shapley、规模优先的算法实验、新风险校准、完整联排和多阶段策略树。 |

真实案例与正式实验准入仍依各自既有证据门。本文审查没有生成新模型、优化结果、ORACLE证书或PR。本轮结论为**保留工作题目与两项候选贡献，原创性待定**。

# Phase 2.2 B0 Industry Parameter Evidence Research

日期：2026-11-30。结论：**发现可核验的行业机制、能力观察和费用拆分资料，但未获得当前实例的W、C_pre、F_pre及完整增量费用区间。B0-Strict保持BLOCK；B0-Parametric仅具备条件性设计依据，当前数值实施仍BLOCK。**

研究对象保持Buffer form × Buffer position × Disruption location。生产和运输是形成保护库存的前置机制，本轮不建立正常生产排程、车间调度、车辆路径或新网络设计，不校准真实风险事件。

## 1. 正式基线与研究范围

已重新读取数据审计和扩展设计指定材料，复核原42项参数登记、源12张Excel及编译门。分支v2.5-phase1-numerical-certification；HEAD为02143f46cab6e6a173a0f495e21b20d21311096f。915项冻结文件、4份上游清单身份、5份登记代码身份与此前审计清单一致；正式数据目录仍包含未跟踪文件，不能仅凭HEAD复原。

原汽车网络12节点、11弧，BOM87,059条；一Pack消耗三种源组件10/6/4。20期对应battery-supplier_trans→battery-supplier_prod组件上游流转，1期对应PROD→T1完成Pack，另1期对应T1→zp7运输。源字段为arcs.process_lead_time_l_ij，收货代码按t+lead；不是风险持续期或电芯数量。源期61–74映射相对1–14，τ=0在运营窗开始前。原3,003 BEV/28组及其期限保留；源普通库存/历史电池信用仍按RSP-C剔除。L1仍为预置组件累计放行，L2为Pack生产能力，L3为T1→OEM运输能力。原B=rK、K=215/644/1073不变。

本轮未以V3.3、旧Gate 4A或Scenario Agent替代任何Phase2.2数据。baseline_identity.json与protected_input_sha256.csv记录输入身份；prior_parameter_register_review.csv逐项关联42个旧参数，不覆盖旧分类和取值。

检索侧重2018–2026年学术研究、OEM/电池企业原始资料、政府实验室和机构文件；保留2015年预警概念经典资料。主题覆盖release/forecast/pre-launch/warning，nameplate/output/utilization/reserved capacity，Pack logistics/handling/payload，non-cell processing/holding/capital。18份来源、23条证据均打开原始正文或作者稿相关段落核验，不把搜索摘要作为数值参数。源网页/PDF未下载成新的正式数据集，外部文件字节SHA未捕获；URL、访问日期和定位保存在来源登记及access log，不冒充外部文件已字节冻结。

## 2. 准备窗口：找到的是不同时间概念

|已核验资料|实际含义|对W的限制|
|---|---|---|
|Bosch 2024手册，生产release 4周、材料release 8周|供应合同释放规则，可有书面例外|不是风险预警窗口，亦不保证企业有相同长度的额外保护准备权|
|Sanci 2019博士论文，Ford合作研究的pre-launch章节|产线就绪到项目启动之间有有限预生产机会；库存受可用能力限制|“数周”是情境描述，无可迁移的电池窗口上下界|
|Sheffi 2015预警研究|检测可早于、同时或晚于影响；预警与上游事件时间也可能不同|不能假设所有风险都有正准备时间|
|BatPaC工艺时间|电芯化成/老化与Pack装配工位分别有自己的时间|不是采购交货期，更不是企业的W|

Bosch条款定位§2.2.1–2.2.3、pp.9–10，明确释放规则和能力管理须按合同处理。[Bosch原始手册](https://assets.bosch.com/media/global/bosch_group/purchasing_and_logistics/information_for_business_partners/downloads/logistics_docs/supplier-manual.pdf)。Ford合作作者论文的Chapter5讨论的是项目启动前资源与预备库存，不是根据未来风险结果选时间。[Sanci 2019原文](https://deepblue.lib.umich.edu/bitstream/handle/2027.42/151487/ecesanci_1.pdf?isAllowed=y&sequence=1)。检测提前量与一般采购提前期应分别定义。[Sheffi原文，pp.32–34](https://ctl.mit.edu/sites/default/files/Preparing%20for%20Disruptions%20Through%20Early%20Detection.pdf)。

因此W应定义为获准保护准备开始至τ的时间。可以是常态预置计划窗口；若定义为某个预警之后的准备时间，则需额外证据说明信息何时可见，不能让事前决策预先知道完整风险情景。本轮保持共同事前政策与冻结揭示时点。

**没有识别出可迁移的真实W或短/中/长数值区间。** 表中4/8周只保留为规划制度参考。即使换算为28/56日历日，也不能自动成为当前源期间的W。无专用开盘且采购全走源链时，20/21/22期分别是C/T/O到位的物理必要时间；W≥22也不保证采购、能力、资金和仓位存在。短/中/长参数的基准、下界和上界全部NULL，不能把三个标签硬填成14/28/56。

preparation_window_evidence.csv同时区分电芯生产时间和Pack工位节拍；工时、工位节拍、批次穿越时间和物流服务承诺都不能互相代替。

## 3. 生产能力：有真实观察，没有当前可分配配额

Volkswagen官方2021年资料给出Braunschweig两期各250,000套、完整爬坡后最多500,000套MEB电池系统/年，并明确第一期已满负荷；这支持产能与已占用资源必须分开，未提供当前案例的准备剩余量。[Volkswagen原始资料，扩产及负荷段](https://www.volkswagen-group.com/en/press-releases/powerful-battery-systems-from-braunschweig-volkswagen-group-components-fires-up-the-next-production-stage-17138)。

BMW 2024年Leipzig公告给出两条线最多300,000套高压电池/年，且说明处于爬坡阶段，不能将额定年度能力当作实绩或每日可用准备量。[BMW公告，高压电池部分](https://newsroom.bmwgroup.com/global/production-launch-of-the-mini-countryman-electric-at-bmw-group-plant-leipzig)。

CATL 2024年报p.21明确区分676GWh产能、516GWh产量和76.33%利用率。这是集团多基地、多产品能量口径；不识别当前T1 Pack线的日历、产品匹配、维护和承诺，故不能用其补数23.67%当C_pre。[CATL原始年报](https://www.catl.com/uploads/1/file/public/202503/20250317094543_6ig9e0mwng.pdf)。

当前可使用的概念是**事先承诺给保护库存的可分配生产配额**，而不是“所有没生产的产能”。其来源应是管理批准、供应合同或可核验的独立容量包络。现有源294 Pack/期只覆盖风险后61–74；跨企业年度观察不能填补风险前日历。C_pre的实际基准/区间保持NULL。

不得将500,000或300,000除365得到当前Pack/期，也不能将GWh除一个假设Pack电量后套入源模型。BatPaC的产量/工作日仅可作为其自身工程模型分母，不是当前工厂的工作日证据。

## 4. 运输：操作量、处理量和可分配运力分别记录

BMW官方物流案例为两辆车、8km往返、每车每日最多12个往返，服务的是仓库至电池生产车间的Cell/module入厂运输。其路线和货物并非T1成品Pack→OEM；无每车Pack载量与正常占用数据，不能转为F_pre。[BMW原始运输说明，开头操作段](https://newsroom.bmwgroup.com/global/lower-emissions-transport-electric-trucks-for-electric-components)。

DB Cargo的Bremen中心提供JIT/JIS排序、约240个module/日处理量及840个PHEV、670个BEV电池储位。这是处理/储存信息，模块不能无配比换成Pack，储位也不能换成每日发运，更不是闲置能力。[DB原始factsheet，Battery center段](https://www.deutschebahn.com/resource/blob/7264920/3de1116f7ac2f51458f41222ecb34291/220207_factsheet_ALC_Bremen-data.pdf)。

F_pre需要同一时窗的货物/包装载量、可承诺车次、正常任务、装卸与往返时间或已核验的Pack配额。本轮未获得当前路线这些字段，因此F_pre保持NULL。费用资料单列在buffer_cost_evidence.csv，不以运价、路程或JIT名称证明运力剩余。也不为此建立车队、发车时刻或车辆路径优化。

## 5. 增量加工：拆分方法更充分，当前费用区间仍缺

最直接的新增依据是BatPaC第三方购入电芯的Method2：将电芯购入作为独立输入，后续制造账户剔除电芯阶段的相应投入，避免将全Pack价再加一次Cell成本。相同手册的制造流程区分工序、采购配件、劳动与固定费用；当前10/6/4材料的物理身份仍以源BOM为准。[Argonne手册，Table9.11及§9.6](https://publications.anl.gov/anlpubs/2022/07/176234.pdf)。

同一手册基线表可算得module＋Pack工序约0.64 worker-hour/Pack；配合该版本默认25 USD/worker-hour，约16 model-USD/Pack仅是直接劳动分量，不是完整加工费、当前企业成本或其下界，价格基期亦不作未经披露的统一。本轮没有运行BatPaC、重估制造模型或用该分量改正式费用。

Argonne 2024报告明确2023美元口径，并将25与50 USD/hour作为人工费敏感性案例。它是模型试验，不能当观察到的市场工资区间，也不能将另一版本劳动系数不经范围/年份核验直接相乘。[Argonne 2024报告，pp.24–25](https://publications.anl.gov/anlpubs/2024/01/187177.pdf)。Cotterman等的作者稿进一步区分Cell与module/Pack劳动内容，其worker-hours不是穿越时间；出版社403已记录，采用NSF公开作者稿定位核验。[作者稿§5.3](https://par.nsf.gov/servlets/purl/10522396)。

原27/19可由同一EV示例的108/76重新核对；原1.30–1.57确为七个不同设计的Pack/cell比包络。两者可继续作为冻结的**价值代理**，不构成某一企业的概率区间。r−1=0.30–0.57描述非Cell价值包络，可能含结构、控制、热管理、制造/费用与收益，不是纯加工增量。[BatPaC5.0更新pp.4–5](https://static.nhtsa.gov/nhtsa/downloads/CAFE/2023-NPRM-LD-2b3-2027-2035/Argonne-Databases/Documentation/BatPaC%205_2022_Summary%20of%20Updates%20%26%20Changes.pdf)、[BatPaC4.0 Figure5 row20](https://static.nhtsa.gov/nhtsa/downloads/CAFE/2021-NPRM-LD-2024-2026/Argonne%20Databases/Documentations/Summary%20of%20Updates%20and%20Changes%20in%20BatPaC%204%20(Oct%202020).pdf)。

PEM/VDMA 2026指南确认Pack形成还涉及电气、机械和热管理部件；不能把这些费用全部误称为Cell加工劳动，也不能因读到新架构就改源BOM。[原始指南，Design and Operating Principle](https://vdma.eu/documents/34570/35405938/Production%2BProcess%2Bof%2BBattery%2BModules%2Band%2BBattery%2BPacks%2B%282026-03%29.pdf/c0b5ed59-8713-074d-5db2-fab4fee69410?filename=Production+Process+of+Battery+Modules+and+Battery+Packs+%282026-03%29.pdf)。

因此需要当前产品规格和成本边界，才能把采购非Cell部件、增量劳动/能源/处理合成k_P；当前k_P的基准和上下界保持NULL。

## 6. 运费：有公开单点，无法给当前提前运输费定区间

Frank等2024论文基于报价讨论二次寿命Pack运输：1000km、90%载荷、含ADR运输与包装，估计每次200 USD/Pack。它不是本案例全新电池的提前T1→OEM运价，报价年份/税费和当前匹配路线亦未给出。[原文Figure8前运输费用段](https://www.mdpi.com/2313-0105/10/5/162)。

200/1000的算术比不是可用于任意距离的边际费率，因为固定装卸、包装、返空、危险品服务和装载均可能变化。不能以单点人为扩成100–300或其他“可信区间”。当前k_F和上游运费基准/上下界NULL。可使用路线级固定费用＋里程/重量费用＋包装/处理的核算框架，但各项需要真实报价或独立来源；本轮不选路、不排车。

## 7. 持有成本：找到的三类比率不能合并

BMW 2024年报p.53给出12%的税前集团WACC，可作为明示的机会资金成本参考；它既不是T1融资价，也未含电池仓储、保险或陈旧风险，不能充当三位置相同的全部h。[BMW原始年报，Strategic management at Group level](https://www.bmwgroup.com/en/report/2024/downloads/BMW-Group-Report-2024-en.pdf?page=314)。

Gaur等的电池供应链案例Table5给3% holding rate，符号表将IH定义为每模型期费用，但缺少可直接迁移到当前日历期间的对应；化学体系与当前SKU的匹配也未建立。论文在线发表于2025，卷期为2026年第77卷，不混淆年份。3%不能默认为年率或日率。[JORS原始全文，Tables2/5及§5.2](https://www.tandfonline.com/doi/pdf/10.1080/01605682.2025.2497855)。

ISM文章的20%–30%是泛行业讨论，且明确无统一基准、费用口径依纳入项目变化。原文并不为汽车电池三个节点提供相同年化库存价值分母，因此不采用作数值边界。[ISM原文，Meaning of the Metric](https://www.ismworld.org/supply-management-news-and-reports/news-publications/inside-supply-management-magazine/blog/2022/2022-01/the-monthly-metric-inventory-carrying-cost/)。

未来可用h_{n,t}=r^{fin}_n V_{n,t}Δt/year＋不重复的仓储、保险、处理与陈旧费用。前提是融资主体、所有权、在制/在途归属、存货价值、日历和计息口径一致。不得将3%、12%、20%–30%拼成上下界；也不得再把BatPaC营运资本占年度变量费用的比例当年持有率。现有h_C/h_T/h_O全部NULL；细分分量可采用独立支持的代理，但必须保持条件性。

## 8. 可迁移性、单位与来源可访问性

A级表示可核验企业/机构运营数据或官方业务规则；B级为定义清楚的学术/技术研究；C级为泛行业或存在明显外推限制的代理；D级为未有可靠支持的假设。评级针对证据本身，另有transfer_grade与direct_current_instance_support：官方产能A级并不意味着可直接迁移为当前C_pre。没有给未经支持的D级数字寻找装饰性引用，也没有将NULL作为零。

所有成本逐行保留币种、单位、价格年/未知、含材料与增量属性、税费/未知和调整需求。USD/kWh不能在当前Pack能量缺失时转为源kit金额；未知年份不以出版年假冒价格基年；跨地域费率不擅自汇率或价格指数换算。未做任何实际价格调整或新基准赋值。

原始18份来源相关正文/作者稿均已核验。Ford2022 IJPR的出版社正文和PDF403，不能确认其最终版本的所有数值；本轮只使用单列的2019论文，不将两版本等同。BMW无query的整份PDF初次被工具大小限制，带query的同一官方文件可读；querypage314不是WACC定位，正确印刷页为53。NHTSA旧跳转短暂失败后原始静态地址及Figure5已核验。source_access_log.csv保留全部这些限制，不假称已访问机密企业数据或做过穷尽式系统综述。

## 9. 参数方案与科研决定

b0_parameter_ranges.csv有30项。凡NEW_B0_TARGET，W、C_pre、F_pre、供应、加工/运输/节点持有、可用仓位及新资金账户的基准/上下界均NULL并标BLOCK。有数值的是冻结结构、独立数学可达性、既有工程代理或明确标识的外部参考，均未写入模型。42项旧登记保持原值。

推荐继续**以可承诺生产/运输配额形成缓冲的B0参数化框架**，不扩成正常业务调度或VRP。最先补三个管理输入：获准准备窗口、可承诺生产配额、可承诺提前运输配额；随后核验采购承诺与同一预算账户。公开技术资料主要支持费用拆分、参考范围和机制，而不能代替这些特定管理承诺。

Strict仍缺当前实例数据。Parametric可以做符号阈值和条件性设计，但目前不能形成证据完备的数值运行协议；不能为获得非零缓冲任意设置比例/窗口，也不能保证预算绑定或位置结论稳定。详见b0_parametric_design_recommendation.md。

|决策字段|状态|
|---|---|
|PREPARATION_WINDOW_EVIDENCE|CONTEXT_ONLY; CALIBRATED_W_BLOCKED|
|PRODUCTION_CAPACITY_EVIDENCE|NAMEPLATE_VERIFIED; C_PRE_BLOCKED|
|TRANSPORT_CAPACITY_EVIDENCE|OPERATIONS_VERIFIED; F_PRE_BLOCKED|
|PROCESSING_COST_EVIDENCE|DECOMPOSITION_SUPPORTED; INSTANCE_RANGE_BLOCKED|
|TRANSPORT_COST_EVIDENCE|OTHER_LIFECYCLE_REFERENCE_ONLY|
|HOLDING_COST_EVIDENCE|CAPITAL_AND_CASE_REFERENCES_ONLY; NODE_RATES_BLOCKED|
|B0_STRICT_FEASIBILITY|BLOCK|
|B0_PARAMETRIC_FEASIBILITY|CONDITIONAL_SYMBOLIC_DESIGN; NUMERIC_PROTOCOL_BLOCKED|
|PARAMETER_TRANSFERABILITY|LIMITED_CONTEXT_NOT_OPERATIONAL_CALIBRATION|
|RECOMMENDED_B0_DESIGN|DATA_GATED_AGGREGATE_BUFFER_PREPARATION_QUOTAS|
|MODEL_IMPLEMENTATION_READINESS|BLOCK|
|SOLVER_EXECUTION_AUTHORIZED|FALSE|

正式模型/代码/数据/BOM/风险集/L1–L3/CCG/实验配置改动均0；Gurobi、optimize、ML均0，无PR合并。行业检索不是实际事件风险校准。结论保留负向结果，不因证据可检索而解除原BLOCK。完成后停止，等待人工审阅。

## 10. 交付完整性核验

10份指定交付文件齐全。research_validation.json记录22项静态检查通过，涵盖18份来源/23条证据关联、12条成本记录、30项参数及NULL规则、42项旧登记逐行关联、12项缺口、24条访问记录和必要算术核验。1,545个受保护输入的SHA-256全部未变，7份原有tracked修改保持原状，独立研究目录以外的Git状态未新增变化。sha256_manifest.csv记录本目录产物身份；不包含清单自身。

这些检查确认交付结构与本地输入完整性，不将程序检查冒称为外部来源含义的独立实证认证。外部公开资料的相关原文核验与迁移限制单列于source_registry.json、source_access_log.csv和证据表。可用`python -B docs/phase22_b0_industry_evidence/finalize_research.py`重新检查本地包；脚本不导入正式模型或求解器，也不读取新求解结果。

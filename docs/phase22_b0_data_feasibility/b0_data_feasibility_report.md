# Phase 2.2 B0 Data Feasibility Audit

审计日期2026-11-30。结论：**B0-Strict: BLOCK；B0-Extended: CONDITIONAL，尚未达到模型实施准入。** 现有网络、配方、风险后能力与提前期可以复用，但没有形成一个有真实准备窗口、准备期剩余能力和匹配准备经济账的数据实例。缺数据是实例未定义，不是求解器证明模型不可行；零保护计划的数学存在也不代表已经具备可验证的非零缓冲形成实验。

## 1. 数据身份与范围

当前分支v2.5-phase1-numerical-certification，HEAD为02143f46cab6e6a173a0f495e21b20d21311096f，既有7份tracked修改保持原状。正式基线为artifacts/v25_phase22_20261110_222857。部分正式目录和文档未被Git跟踪，故本轮重新核验915项冻结文件SHA、4份上游清单自身SHA、5份代码身份、上一轮审查及扩展设计SHA，并直接核对原ZIP/XLSB字节哈希。详情见baseline_identity.json和protected_input_sha256.csv。

原XLSB SHA256为`1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e`，ZIP为`dec8343a2c63f434452efc3e9ec31fac2f81f508b77baeb9a80b3b8035595ed5`。ZIP只含同一XLSB，没有隐藏的财务表或准备期附件。本轮逐表读取12张表，用现有纯数据编译器核验网络/BOM，不导入求解器。source_sheet_inventory.csv保存全部字段和日期覆盖；raw_battery_source_trace.csv保存75条电池相关原始记录及真实Excel行号，原始数据未改写。

恢复并读取了docs/phase22_model_audit与docs/phase22_model_extension_design，特别是用户列出的六项核心设计文件。上一轮的代表规则问题与模型研究BLOCK保持，当前数据审计不代为修复。

本轮只使用Phase2.2及其哈希登记的V2.5上游证据。文件搜索发现旧v22目录也有fixed_plan结果，其字段为其他网络风险和运营优化输出，不是当前实例的正常业务计划；不作数值转移。V3.3、旧Gate 4A、Scenario Agent及Oracle pilot均不作数据来源。现有历史求解结果中的可行排程是条件优化见证，不能改名为企业已执行/已承诺计划。

|原始表|记录数|对本任务的含义|
|---|---:|---|
|products|28,049|SKU/组/transportation_size_s；电池相关size均0，不识别车辆装载量|
|nodes / nodes_inflow|12 / 44|网络节点、允许输入资格；资格不是采购数量承诺|
|arcs|11|起终点、process_lead_time_l_ij、输出组|
|capacity_at_arc|154|11弧×61–74期，全部在风险后窗口|
|max_flow_product_per_arc|365|61–70期产品上界，电池记录0|
|max_flow_group_per_arc|20|61–70期发动机/齿轮组上界，电池记录0|
|operations|15|物料组转换与启用系数，不是机器工时、费率或最小装车量|
|BOM|87,059|配方/车辆配置；49条单位自关系按冻结编译器处理|
|demands|28,000|每VIN数量1，交付期61–74；没有订单释放字段|
|initial_inventories|82|第60期期初窗口状态/库存上下界；不是准备成本|
|initial_flows|117|稀疏历史发运；不是完整可重排正常生产运输计划|

这些是原研究案例记录，不应仅因DIRECTLY_AVAILABLE就称为独立核验的企业经营实测数据。分类描述可得性，另以可靠性/来源角色说明案例、代理、假设。

## 2. 准备窗口与20/1/1的真实含义

正式窗口为源61–74，共14期；[冻结实例规格](<REPOSITORY_ROOT>/docs/v25_phase20_prospective_instance_spec.md)明确t=s−60，τ=0在风险后窗口开始前。τ来自研究设计，不是Excel中的真实事故时刻。源period_t是期间索引；冻结文档以日解释，但无实际日期、班次/小时和营业日历，持有费年度换算不能自动套365。

|源arcs的起点→终点|输出组/operations|lead字段|物理含义|
|---|---|---:|---|
|battery-supplier_trans→battery-supplier_prod|battery_componment，原物料1:1流转|20|上游组件发运到PROD收货的弧提前期|
|battery-supplier_prod→battery-supplier_inv|battery_componment→battery，20投入/1输出，BOM细分10/6/4|1|组件投产后完成Pack并到T1库存的提前期|
|battery-supplier_inv→zp7|battery→battery，1:1转移|1|T1 Pack发运至OEM收货的提前期|

代码定位：[弧和状态常量](<REPOSITORY_ROOT>/src/prefab_v25/data.py:5)、[编译与源配方gate](<REPOSITORY_ROOT>/src/prefab_v25/source.py:68)、[t+lead收货](<REPOSITORY_ROOT>/src/prefab_v25/model.py:48)。20不是组件数量、风险持续期或资金占用费率；operations的20是另一项物料投入总数，不能将两者混用或把BOM再乘20。

**未发现可用准备窗口H。** demands只有node_n、product_p、demand_d_npt、period_t；period_t经编译为交付期限，没有释放/接受时间。向前按d_g−22计算，只得到无开盘资源且全路径串行时满足该交付的最晚采购发运时刻，不能得到最早允许准备时间、订单何时已知或H。

历史initial_flows覆盖39、46、53、59、60，电池仅46、53、60。最早一笔历史记录不等于从那天开始连续可用的准备时窗。新B0在无专用开盘资源、全部走源上游弧且0⁻收货后揭示的约定下，组件/T1 Pack/OEM Pack分别至少需要20/21/22期路径时间。这些是**可达性断点**，不证明企业允许提前22期准备。14期风险后窗口也不能镜像成14期准备窗口，否则全路径新采购连组件都来不及到位。

可行的Extended设计是以H/14作尺度表达，显式审查20/21/22断点，H的数值范围上限须来自订单可见性、采购/生产政策或独立批准的研究假设。本轮不选择H、不构造未经来源支持的具体网格。Preparation window审查见preparation_window_audit.csv。

## 3. 历史数据确实存在，但不能当作新保护资源

原initial_inventories第60期：PROD组件930/558/372，严格相当于93套kit；OEM有52个BEV Pack，T1没有相应BEV原始库存行。它们是普通案例开盘量，不是本轮采购的保护资源。RSP-C将普通电池库存与历史信用剔除，不能在B0中免费恢复。

电池历史发运共11条：

|源记录|数量|按实际弧lead得到收货期|能否计入τ=源60的已到位B0库存|
|---|---:|---|---|
|T1→OEM，60期，initial_flows第2行|200 Pack|61|不能|
|PROD→T1，60期，第73行|159 Pack|61|不能|
|上游组件，46期，第48/51/54行|9470/5682/3788，947kit|66|不能|
|上游组件，53期，第49/52/55行|4220/2532/1688，422kit|73|不能|
|上游组件，60期，第50/53/56行|4240/2544/1696，424kit|80|不能|

它们可证明案例存在这些发运与弧时序，无法识别此前所有正常任务、总能力或可用余量。尤其不能把历史第46期18,940个组件输出与第67期2,058的能力直接比较来声称违规，因为时间不同且第46期能力未提供。也不能用一条历史发运的数量估计最大载荷或最小批量。

## 4. 风险前生产能力

Pack生产弧在61–74期各294 Pack/期，14期总输出上限4,116 Pack；这不是准备期余量。operations给的是20组件总量→1Pack，BOM精细为10/6/4；没有机器台数、劳动小时、工序日历、换型或准备期维护数据。现有模型以单条弧总输出共享能力表示生产，不把组件投入总数当设备工时。

对同一真实准备期s，若普通与其他承诺相互不重叠且完整，才可定义：

\[
R^P_s=C^P_s-p^{normal}_s-p^{other}_s,\quad
p^{protect}_s+p^{normal}_s+p^{other}_s\le C^P_s.
\]

当有其他合格输出品项时，扣减的是同一弧各输出品项数量之和；当前Pack配方对应BEV。还必须同时执行每种组件的正常/保护到货、10/6/4耗用和库存平衡，以及存在的产品/组上界。若普通任务允许重排，则应在未来另案把普通订单到期/BOM/能力联合建模；不能仅减一个总量就宣称不挤占。

当前缺C^P_s的准备期日历、完整p_normal、其他承诺、正常材料与仓位预留。因此不能计算R^P_s；第60期历史159不能补足这些字段。demands与BOM可严格推导BEV共需3,003 Pack和30,030/18,018/12,012组件，但不能推导何时生产、已占用多少。`4116−3003=1113`不是剩余产能，库存、提前期和交付分布均会改变启动时点。

三种处理方式：A使用实测剩余能力当前无数据；B以ρ_s乘准备期总能力只能标为情景且ρ未识别，本轮不选比例；C用明确上下界作敏感性更透明，但真实上下界也缺失。仅非负性给0≤R≤C_pre；将源294作为准备期总能力或上界必须另作“总能力稳定”假设，不能称源数据支持的历史界。详见pre_disruption_capacity_audit.csv。

## 5. 风险前运输能力

T1→OEM在61–74期各294 Pack/期；上游组件弧只在67、74各2,058个组件输出单位，其余源窗口为0。上游三个SKU共享能力，平衡kit发运用20u，不能给每SKU各一份2,058，也不能把它称为2,058套kit。两条不同物理弧在14期恰有相同4,116数值总量，单位分别为Pack和组件，不能相加或视为等容量。

对运输同样必须保留f_protect+f_normal+f_other≤C^F_pre，且正常/保护Pack分别从实际库存扣除并在s+1收货；上游按Σ_i q_i≤C^U_pre、各组件供给/采购资格与20期收货执行。总能力、既有占用、剩余能力三者不等价。没有准备期运输日历与完整普通运输计划，不能把294解释成可全部用于提前运输。

products的transportation_size_s对BEV和三种电池组件均为0，无法识别Pack体积/重量、车型或载货量；当前模型直接以输出数量约束弧。operations的alpha/beta在当前代码中不构成最低装载或固定开车费用，没有相应车辆数/最小装载约束。仅数量整数意味着Pack不可分，不意味着整车批量。Excel没有路线运价、装卸价、运输批量或最小装载字段。详见pre_disruption_transport_audit.csv。

## 6. 成本来源、缺失与重复计算

全部12张表的字段未出现采购价格、币种、加工费、持有费、仓租、装卸、运价或财务预算。源capacity是数量、inventory是库存上下界，均不能当费用。项目中找到的是Phase2.1外部成本证据登记和正式归一化成本网格，没有匹配本源案例/准备日期的采购财务流水。检索范围为本项目、源XLSB/ZIP和版本相关冻结文献证据；不宣称已检索用户全部磁盘或尚未提供的企业系统。

已有c_C=1是归一化kit内容代理；同能量口径的外部工程模型108/76给r=27/19，另登记1.30–1.57设计比范围。它不是源三组件的物料账单，也不能识别剔除材料后的纯加工费。OEM的δ=0/5%/10%/20%是冻结敏感性，不能作为路线运费事实。当前程序未含库存持有或风险后费用目标。

原position_cost_evidence.csv登记的APQC/ASCM/CSCMP/FHWA只提供成本类别、广泛年度持有背景或宏观物流账户。本轮只读取既有登记，不外联复核其当前网页；其中ASCM年度10%–35%不能直接变成源地点费率、δ或B0准备成本范围。公共资料可补充结构代理，但匹配运输费用通常仍需路径、模式、载荷、日期与报价。PUBLIC_EVIDENCE_REQUIRED表示需要补证，不表示已经找到适用数值。

成本口径应分开：新采购材料一次计入准备现金支出；Pack加工、提前运输是其后的增量；持有费按所属时间/位置/在途在制账户另计；普通历史采购的沉没价值没有实际金额记录，也不因RSP-C剔除资源就变成免费新资源。若Pack到位价已含Cell材料，不能再完整加一次Cell价；若δ已含运输/持有，拆项后不能重复加δ。全价/增量/沉没/持有分别列于cost_data_inventory.csv。

## 7. 数据能否串成B0

|环节|源支持的物理关系|B0仍缺的数据|
|---|---|---|
|组件准备→PROD|三种合格组件输入资格；20期弧；每kit10/6/4|采购可得数量/日期、采购价、准备期共享运力|
|PROD→T1 Pack|每Pack精确扣10/6/4；生产1期|准备期生产及正常材料占用、增量加工费|
|T1库存|已完工Pack，1 Pack是同一物料|准备期可用库位、持有费；源T1 BEV上限未提供|
|T1→OEM|1:1运输，提前期1，晚到不计已到位|准备期运输日历/占用、路线费/装卸及库位|
|τ时已到位库存|C0/T0/O0由实际收货流账导出；L1保持累计放行|可行完整准备排程与相应资金账户|

以扩展设计约定为准，−1期生产到0⁻只能成为T1 Pack；需−2期投产、−1期发运才能在0⁻成为OEM Pack。不得把未完工Pack或在途计入已到位量。若存在跨τ任务，则违背当前B0完成边界，其风险暴露另需定义，不能在数据清洗时默默补进。

正常业务是否受挤占目前不可认证：既缺普通准备期订单/作业，也缺占用的材料与空间。即使假设得到了弧残余能力，仍须核对普通订单BOM的保留物料和库位。RSP-C的“普通电池信用为零”是研究纳入边界，不代表真实正常生产/运输的占用为零。

## 8. 分类、最小数据方案及建议

42项参数登记分为14 DIRECTLY_AVAILABLE、6 DERIVABLE、3 PUBLIC_EVIDENCE_REQUIRED、5 SCENARIO_PARAMETER、14 UNAVAILABLE；每项带文件/Sheet/字段、单位、公式、可靠性与实施影响。计数受审计粒度影响，不能当作数据完整度百分比。源可读数量、模型假设和案例经营实测严格区分。

B0-Strict目前不能形成有实际准备含义的完整实例。B0-Extended可在未来审批后构造情景/阈值模型，结论须条件于H、剩余能力/供应/储位假设与相对费用；当前没有选择这些数值或宣称已经可运行。详细两版比较和必要/非必要成本见b0_minimum_data_requirements.md。

明确推荐：先补H/订单可见性和正常业务占用的数据，再冻结同一账户成本/区间；若本源案例始终无法取得准备期实际记录，转为有出处、已预注册的Extended条件性机制研究，保留A作静态基准，不包装成企业真实经济最优配置。区间无依据时继续BLOCK，不因“参数可设”而准入。

## 9. 准入判定

|状态字段|结论|
|---|---|
|BASELINE_IDENTITY|PASS|
|PREPARATION_WINDOW|BLOCK|
|PRE_DISRUPTION_PRODUCTION_CAPACITY|BLOCK|
|PRE_DISRUPTION_TRANSPORT_CAPACITY|BLOCK|
|PRODUCTION_COST_AVAILABILITY|PROXY_ONLY_INCREMENTAL_UNAVAILABLE|
|TRANSPORT_COST_AVAILABILITY|BLOCK_MATCHED_TARIFF_UNAVAILABLE|
|HOLDING_COST_AVAILABILITY|BLOCK_MATCHED_RATE_UNAVAILABLE|
|BOM_STATE_TRANSITION|PASS_PHYSICAL_MAPPING_ONLY|
|B0_STRICT_FEASIBILITY|BLOCK|
|B0_EXTENDED_FEASIBILITY|CONDITIONAL_NOT_EXECUTION_READY|
|RECOMMENDED_DATA_ROUTE|DATA_COMPLETION_THEN_EXPLICIT_EXTENDED_THRESHOLD_PROTOCOL|
|MODEL_IMPLEMENTATION_READINESS|BLOCK|
|SOLVER_EXECUTION_AUTHORIZED|FALSE|

本轮Gurobi/optimize/ML调用均0，无正式模型/代码/数据/BOM/风险/CCG修改，无新闻搜索、PR合并和原审计覆盖。纯读取与静态核验结果见audit_validation.json；受保护文件与源Excel最终哈希一致后交付。完成后停止，等待人工审阅。

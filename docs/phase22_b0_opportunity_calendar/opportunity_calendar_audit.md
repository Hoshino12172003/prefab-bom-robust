# Phase 2.2 B0 Exogenous Opportunity Calendar Feasibility Audit

日期：2026-11-30。**行业层面存在班次、提货日、收货预约和额外交付审批等时间机会机制；没有恢复出与当前匿名案例、具体物料和保护订单相匹配的外生机会日历。Calendar-constrained B0当前BLOCK；Free-timing B0保留合法JIT作透明理论基准；Scenario-calendar仅条件性设计，未冻结数值。**

研究对象仍是Buffer form × Buffer position × Disruption location。本轮没有建立正常生产调度、机器排程、工序排序或车辆路径模型。

## 1. 基线恢复和版本边界

分支`v2.5-phase1-numerical-certification`；HEAD=`02143f46cab6e6a173a0f495e21b20d21311096f`；正式冻结实例`artifacts/v25_phase22_20261110_222857`。重新核验915项冻结条目、4份上游清单、5份登记代码及上轮JIT包哈希，保护1,606个已有输入；原7份tracked修改保留。

重新只读读取XLSB12张表并编译：12节点、11弧、87,059条原BOM；3,003 BEV/28组，每车1 Pack。源SHA为`1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e`。

- C在battery-supplier_prod，代表10/6/4平衡组件kit，不是单颗Cell；一kit加工形成一Pack。
- 上游组件流转20期，PROD→T1加工1期，T1→zp7运输1期。零专用保护开盘、全作业完成≤0⁻时，三个状态路径的必要时间为20/21/22期；不是企业真实准备或预警窗口。
- τ=0，确定收货阶段0⁻先于风险揭示；风险后源61–74映射1–14。L1仍为终端未加工组件累计放行，L2/L3仍为原生产/运输弧能力。没有新增Γ或风险类别。
- 原源码只直接决策终端x_C/x_T/x_O及旧预算B=rK；没有正式实现风险前u/p/f、机会日历或持有费。新增事件流仅为研究设计。原完整BOM、非电池背景和风险后交付约束保留。

实际来源见`src/prefab_v25/data.py:5-21`、`source.py:68`及battery BOM/lead gate、冻结`direct_diagnostics.py:36-79`。源capacity只有61–74期，风险前能力记录为0；订单没有release字段，源文件没有绝对日期/星期、班次、预约或验收可用时间。历史电池发运不等于允许的准备机会，且RSP-C不纳入其普通供给信用。

四组指定目录及其重点文件已读取；18份既有来源、23条既有证据和42项参数登记均本地核对，三张`prior_*review.csv`/`parameter_register_calendar_review.csv`逐项保存关联。未使用V3.3、Scenario Agent、旧Gate4A或Oracle pilot输入。

## 2. 新评级与核验范围

本轮评级严格采用新定义：A＝**当前案例企业直接证据**，B＝汽车电池行业可靠运营证据，C＝其他汽车供应链或学术代理，D＝未验证假设。此前“官方资料即A级”的评级含义不同，不能原样继承；这不是否认旧原文真实性，而是重新判断案例匹配性。

本轮19条证据：生产7、运输6、收货6；A0、B5、C14，未将D假设放进运营证据表。13份相关来源中9份新增原始文件/页面、1份旧BMW原文重新核验，另3份引用哈希未变的既有原文核验记录。既有18份来源并非本轮全部重新联网阅读全文。

每条证据给出原始链接、机构、版本/年份、定位、对象、时间含义、单位和迁移缺口。原始公开正文核验优先；未下载替换已有数据，也未保存新的正式训练/模型数据集。外部网页/PDF字节SHA未捕获，不能声称外部全文已字节冻结。检索为面向本问题的定向核验，不是穷尽系统综述。

## 3. 生产机会：有运营制度，无本案可用开工表

|问题|核验结果|对本案的结论|
|---|---|---|
|Pack生产是否依班次运营|BMW Gen6装配公告说明两班运行，B级|有工作制度，不给班次起止/日期/额外配额；不能推断只许班初投产|
|是否只有固定批次可开工|未恢复本案例批次表、换线周期或最低加工批量|NULL；不设置固定批次/最小批量|
|何时可知生产订单|一般汽车供应链有release/freeze制度，C级|需求信息、采购承诺与物理开工许可分开|
|容量是否提前锁定|MBST要求按期间报正常/最大班次能力；学术有预留机制|没有保护订单的预留数量和日期，不能视为可用C_pre|
|最早释放与最晚截止|无本案订单释放/机会日期|只有B0完成≤0⁻是研究边界，不是企业截止政策|

BMW的运营班次来自[2026-10-01原始公告，开头运行段](https://newsroom.bmwgroup.com/global/series-production-gets-underway-bmw-group-officially-opens-plant-irlbach-strasskirchen)，不是匿名源案例。Porsche资料描述测试后发运的流程，未公布可用于本案的批次或日历。[原文Production stages/Shipping](https://newsroom.porsche.com/en_AU/2026/innovation/porsche-tech-news-smart-battery-shop-41928.html)。

KIRCHHOFF的冻结释放规则只给需求冻结背景；不能将其4天至2个日历周直接转成B0窗口或开工禁区。[原始手册p.5 §3.3.1](https://www.kirchhoff-automotive.com/huEN/company/purchasing/downloads/north-america?cHash=db5e51efaa4056aa4ae80ba1691541a2&did=309&download=KA_SUPPLIER_Logistics_Manual__V_1.3_01.pdf&no_cache=1)。其前4天的日历/工作日基础未进一步说明，保留这一限制。

既有Bosch4/8周release指向承诺边界，不是当前企业最早开工时点；BatPaC工作日/班次数是工程基线假设；Sanci预留容量研究支持机制而非本案已签资源日历。对应P05–P07只作C级背景，不产生日期或数量值。

## 4. 运输机会：先分清四种不同量

运输提前期是发出至到达的时间映射；发运机会是允许/可选择的日期集合；运输能力是每机会可用数量；费用是货币。它们不能互相代替。

- B级BMW资料有电池Cell/module厂内补给的轮班和往返频度；不是成品Pack到OEM的固定发车表，亦无载量/保护份额。[原始运输段](https://newsroom.bmwgroup.com/global/lower-emissions-transport-electric-trucks-for-electric-components)。
- B级Porsche资料说明电池供应采用JIS；说明顺序和生产需求耦合，不提供通用周期或本案发运时刻。
- MBST的PUS指定提货日，装载涉及约定窗口；它是C级一般汽车规则，本案没有实际PUS。[原始MBST17/21 §2.1及29/15 §3.4](https://docmaster.supplier.mercedes-benz.com/DMPublic/en/doc/ALD00002454.2025-04.EN.pdf)。
- DRAEXLMAIER公开周交付图是明确标为例子的概念，不是所有路线的统一每周一次规则。[原图p.1](https://www.draexlmaier.com/fileadmin/Supplier_Portal_New/Documents/SLC/Logistic/EN/Forms_of_delivery/Standard-Wochenlieferabruf.pdf)。

最小运输批量没有可迁移数值。FTL/合理集货要求不足以推出每批至少若干Pack，不能加正下界。也没有恢复出本案发运日期相关的运输提前期函数L_F(r)；冻结L_F=1保持，不能用路程、往返频度或费用倒推它。

## 5. OEM收货：预约、物理到达和可用放行分开

DRAEXLMAIER公开资料给出两个配送中心的具体开放时段，预约手册区分不可预约、已占用与可预约格。这是C级其他汽车配送节点证据，不能改名为zp7电池收货日历。[公开配送中心段](https://www.draexlmaier.com/en/supplier-portal/download-center/download-logistics)、[预约手册pp.4–6](https://www.draexlmaier.com/fileadmin/Supplier_Portal_New/Documents/SLC/Logistic/DE/Distribution_Center/Manual_Time_Slot_Booking_Cargoclix_en.pdf)。

开放机会菜单可以事先给定，**选择/申请其中一个时段可能是第一阶段决策**，不能把所选预约当完全不受决策控制的固定日历。普通收货call-off也不自动允许额外保护库存；相应审批是否适用于本案未知，既不默认批准，也不默认拒绝。

Valmet的验收/通知条款有合同条件，10个工作日是可见问题通知期限，不是规定库存必须等待10天；产权转移也不等于生产可用。[原始条款p.6 §10.1–10.2](https://www.valmet-automotive.com/wp-content/uploads/2021/10/va_group_general_purchase_terms_jun_2021.pdf)。BMW进料Cell检查和Pack终检是B级工艺阶段证据，未给OEM Pack收货后的可用时延。Bosch MA附件只适用其配送仓，不构成本案OEM规则。[附件范围与§1.1](https://assets.bosch.com/media/global/bosch_group/purchasing_and_logistics/information_for_business_partners/downloads/logistics_docs/delivery-requirements-ma-attachment-en-world.pdf)。

因此本案OEM开放日/预约表、检验周期、可用放行时点和额外备货审批仍NULL。原模型的到货可用语义不静默改变；不能因外企有检查就给L_F=1另加一天。若发现独立正验收延迟，须先核验其是否已包含在源提前期内、是否与风险后到货处理一致；未完成该语义审查前BLOCK。

已完成生产≠已发运≠已到达≠已放行可用。B0计入的OEM缓冲须满足其正式定义的可用边界；在途或待放行物料不冒充已可用库存。当前只是识别这一证据缺口，没有新增正式检验弧、风险事件或时间参数。

## 6. 外生性和可迁移性的必要检查

每条拟用机会至少需要：企业/工厂/部件与源案例匹配；适用日期与时区；数量/资源单位；普通订单或保护订单的适用范围；时段菜单与预约选择的控制权；τ前信息可见性；例外/加班/加急/额外预约是否允许。

两班制未给时刻表；冻结需求不是冻结全部机器；提前期不是班车；周期发运示例不是当前路线；正常任务总量不是可承诺的保护配额。供应商内部排程可以内生调整时，不应冒充固定外生限制。即使某规则对该企业真实，也不保证它对新增保护订单同样适用。

证据支持“行业存在明确机会约束”，不支持“所有企业都完全不能自由准备”，也不支持“当前企业必然具有这些具体约束”。当前保留Free-timing只是未证实限制下的理论选择，不是证实本案现实自由。

## 7. 事件流和研究路线

详见`event_flow_design.md`。推荐事件分类：组件收货、Pack生产完工、运输发出、物理到达、必要的可用放行、风险揭示。开工/完工和发运/到达通过冻结20/1/1联系，不引入完整车间或运输调度。

无可信案例日历时保留全部合法JIT决策。情景日历只作为已明确批准的确定性参数θ研究，不能作为新增不确定风险ω加入冻结L1–L3集合。当前`calendar_scenario_design.csv`九项全为设计，具体日期、相位、基准/上下界保持NULL，不是可执行实例。

|路线|当前用途|主要限制|
|---|---|---|
|A Free-timing B0|推荐保留作JIT理论/极限基准|不声称企业真实任意时间准备；节点最小持有暴露可为0|
|B Calendar-constrained B0|有实际案例证据后才可进入|当前无A级匹配日历，BLOCK|
|C Scenario-calendar B0|条件性机制设计可以继续|日期/相位与数值协议未冻结；不能选择能让某位置胜出的日历|

完整十维比较见`b0_calendar_route_comparison.csv`。C路线必须覆盖可JIT、机会重叠以及不造成位置差异的情况；预注册日历依据和全部结果口径，不强迫正持有、最低驻留或最低位置份额。几组情景不是独立企业/网络，也不能证明普遍经济位置优势。最优集合仍按R0/R1/展示R2分开，旧代表缺陷不在本轮修复。

## 8. C&CG影响

固定E、可用机会参数θ及确定性事前预约选择进入共同Master，变量不带风险情景下标；τ前不可使用风险后标签。所有保护作业完成且可用≤0、终端含义及风险保持时，服务Oracle仍为min_ω max_y按期服务，接口原则上可保持φ=(C,T,O)。若待放行/在途跨τ，或新增独立检验延迟改变后追索，则超出B0，不能宣称Oracle不变。

完整风险块仍是对相同DE补约束；旧值函数割/支配/缓存只在同实例、同目标且覆盖新端点域时有效。Phase2.2没有可直接原样复用的正式C&CG runner，不能替代为V3实现。事件/暴露线性定义不使整数追索具有一般LP强对偶；无需为这些Master定义虚构整数对偶。

固定有限Ω、共同有界准备域、精确Master/Oracle并逐次加入未含的真实违反或不可行场景块时，有限块生成仍可精确终止；超时、身份不明或未认证可行不能闭合。主服务Master提供UB、全目录可服务政策提供LB；固定服务再min费用时成本界方向相反。事件日期未知或接口未验收时，这只是条件性结构说明，不是算法准入；原可约性HOLD保留。

## 9. 访问限制和未采用材料

公开Mercedes TM网页的原始打开未得到可读正文，搜索摘要未作为证据；使用已打开的MBST PDF和DRA原始预约手册。Bosch V6初次可读页头，后续正文抓取超时；仅保留既有哈希证据的release背景，无新日历事实。EDI手册第三方镜像只作发现线索，未采用其中样例小时表或AV/TV数值。DRA路线详细资料需注册供应商登录，未访问其私有日历。

上述限制均记录于`source_access_log.csv`。没有“未搜索到＝不存在”的推断；目前只可说在给定项目与公开来源范围内未恢复当前案例日历。

## 10. 最终决策

|字段|结论|
|---|---|
|PRODUCTION_CALENDAR_EVIDENCE|B/C机制支持；当前案例开工/批次日历缺失|
|TRANSPORT_CALENDAR_EVIDENCE|B级JIS/组件补给及C级提货规则；当前路线日历缺失|
|OEM_RECEIVING_CALENDAR_EVIDENCE|C级他企预约/开放窗口；当前OEM时段及可用放行缺失|
|EXOGENOUS_TIMING_CONSTRAINTS|行业机制确认；案例适用性/外生控制权未确认|
|FREE_TIMING_JIT_VALIDITY|P0条件下数学有效；不是案例现实自由的认证|
|CALENDAR_CONSTRAINED_B0_FEASIBILITY|BLOCK_CURRENT_CASE_CALENDAR_NOT_RECOVERED|
|SCENARIO_CALENDAR_FEASIBILITY|CONDITIONAL_DESIGN_ONLY；数值日历未冻结|
|INVENTORY_EXPOSURE_IDENTIFIABILITY|给定轨迹/日期可计算；实际暴露/费率未识别|
|BUFFER_POSITION_IDENTIFIABILITY|CONDITIONAL；没有新的经济位置优势证据|
|CCG_REUSABILITY|CONDITIONAL结构；接口、域、认证需另验|
|RECOMMENDED_ROUTE|保留A作基准；C仅条件性待审；B待真实案例日历|
|MODEL_IMPLEMENTATION_READINESS|BLOCK|
|SOLVER_EXECUTION_AUTHORIZED|FALSE|

未新增具体发运日/相位、检验天数、最低批量/驻留、产能比例或费用；未修改原模型、数据、BOM、L1–L3、C&CG和既有审计。Gurobi/optimize/ML/正式实验均0，无PR合并。完成后停止，等待人工审阅。

## 11. 交付完整性

9份指定交付齐全。`solver_free_test_results.txt`保存20项无求解器测试的实际原始输出，检查未知/空日历区别、在制/在途/待放行/可用状态、物料时序、原提前期和证据登记；这些给定事件测试不搜索新政策、不执行正式实验。另`final_integrity_audit.json`的20项包结构、关联、NULL规则与哈希检查通过。1,606个受保护输入SHA及本目录外Git状态未变。

`sha256_manifest.csv`记录本目录产物身份（不含自身），不冒充外部网页文件的字节哈希。`finalize_calendar_audit.py`可重复做本地完整性打包核验，不导入正式模型、求解器或ML。表格生成和基线恢复脚本仅新建本目录文件，不写正式参数；复核程序不重新运行已通过的测试。检查通过仅表示审计包完整，不能解除案例日历缺失、经济识别和实施准入的BLOCK。

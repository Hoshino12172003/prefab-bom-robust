# V2.5 Phase 2.2 独立数学模型审查

审查日期：2026-11-30。结论：**OVERALL_MODEL_AUDIT: BLOCK（下一阶段缓冲机制实验准入被阻断，并非已经发现主MILP物料不守恒）**。

冻结主模型是一个数学上自洽的、事前采购到位状态选择与风险后整数运营相结合的预算约束maximin服务模型。它不包含风险前生产/运输排程，也不以总经济成本最小化为目标。能否作为题目所称“经济含义完整的库存配置优化”使用，需先澄清范围。另有可复现的代表政策选取规则与文档不一致，会影响库存位置机制解释，不能直接准入新实验。

本审查只读原代码、配置和归档结果；未导入Gurobi、未运行正式优化、未训练ML、未联网搜集事件、未改模型/数据/风险集/CCG、未合并PR。所有新增产物在本目录，旧材料不覆盖。

## 1. 正式基线及隔离

分支`v2.5-phase1-numerical-certification`；HEAD`02143f46cab6e6a173a0f495e21b20d21311096f`。预先存在的tracked修改：

- ` M docs/v25_phase1_certification.md`
- ` M docs/v25_phase1_formal_certification.md`
- ` M examples/run_v25_formal.py`
- ` M src/prefab_v25/data.py`
- ` M src/prefab_v25/model.py`
- ` M src/prefab_v25/source.py`
- ` M tests/test_v25.py`

唯一已核验的本研究V2.5 Phase 2.2基线为`artifacts/v25_phase22_20261110_222857/`，audit状态`HOLD_ALGORITHM_INNOVATION_PROBLEM_REDUCIBLE`、formal_design=`FROZEN_EXPERIMENTAL_DESIGN`。审计清单及Phase2.0/2.1/2.1A/2.1B上游共915项SHA全部一致，audit登记的5份模型/数据加载代码SHA全部匹配。

工作区并非干净提交：上述正式Phase2.2目录、相关阶段文档和测试目前属于未跟踪文件。HEAD本身不能复原完整冻结基线；本结论识别的是本地文件内容及其冻结SHA身份，不是声称该目录已进入该Git提交。预先存在的修改和未跟踪研究材料均未整理、提交或改动。

关键构建链：`run_phase22.py → direct_diagnostics.build → audit_joint_policy.prior(run_diagnostics)._block → src/prefab_v25/model.py:_block`。`load_prospective`先调用原XLSB编译器，再筛出3,003 BEV/28严格等价订单组、清零电池原库存并剔除电池历史到货与外生入口。Phase2.0 prospective_manifest.json固定RSP-C、原20/1/1提前期、每日Pack生产/运输294、原OEM装配2000。

`src/prefab_v25/formal.py`仅是更早Phase1六个认证实例入口，不能代替Phase2.2。V3.3动态库存/成本/恢复窗口、Scenario Agent的576条标签和Oracle pilot的98格均不用于本模型正确性或经济性结论。共享XLSB不能建立跨版本等价。

已有证据分别是：55轨迹管理设计、1,944个核心/恢复条件的解析覆盖结果、36个NR参考、184个固定政策服务匹配、6个Direct规模基准、54份既有Direct日志。它们不是本次新实验，也不等同于正式管理MILP全网格已经执行。相关原35项测试归档通过；本次不直接导入原测试fixture，因为其模块链会导入gurobipy，而只做下述纯AST检查。

## 2. 实际两阶段结构与信息时点

令t=1,...,14对应原61–74，风险揭示在新运营窗开始前的τ=0（原60期与61期之间），完整14期风险轨迹在第二阶段已知。代码没有独立τ变量或可优化揭示时间；时点由RSP-C协议固定。

第一阶段只有`x=(C,T,O)∈Z_+^3`，分别是T1生产节点组件kit、T1成品Pack、OEM成品Pack；共同经济预算`c_C C+c_T T+c_O O≤B`。x在情景循环外只建一次；`initial`中的T/O表达式引用同一组x；每个情景的释放K均由同一C和其γ精确确定，不是不同情景选择不同事前库存。Z是共同服务保证辅助变量，不是另一种库存。

实际目标是：

\[
\max_{x\in\mathbb Z_+^3,\ c^Tx\le B}\ \min_{\omega\in S}Q_\omega(x),\quad
Q_\omega(x)=\max_{(I,q,u,y,K)\in Y(x,\omega)}\sum_g\sum_{t\le d_g}y_{g,t}.
\]

Direct等价为max Z，0≤Z≤3003，Z整数，且每个ω均有Z≤其按期数。不是`min C_pre+max C_post`；准备成本只在预算行出现。单情景独立优化是风险专用最优政策，不是同一未知风险下的自适应第一阶段；多情景Direct才共享一个鲁棒x。不能把各单风险解按ω拼接成实施政策。

第二阶段的q、I、u、y、K均使用不同`s{i}`前缀，在揭示后可依轨迹调整。完整轨迹已知是两阶段假设，不是多阶段逐日揭示。若论文声称未来风险逐期未知，则该信息结构不适用，需另案修改，不能在本次审查中补非预见性约束。

## 3. 缓冲形态、物理路径与准备可实施性

|第一阶段变量|τ时点实物|风险后路径与最早可用|经济口径|
|---|---|---|---|
|C|PROD三种组件物理量10C/6C/4C|放行、生产1期、运输1期，最快t3支持BEV|c_C=1，每kit组件内容价值|
|T|T1库存节点完成Pack T|运输1期，最快t2支持BEV|c_T=r，完整Pack价值|
|O|OEM zp7完成Pack O|装配0期，最快t1支持BEV|c_O=r(1+δ)，下游到位价值|

三者确为共同主动决策，并改变追索可行域；不只是把普通inventory变量重命名。普通I是风险后结果。x_C没有再经通用initial_state重复注入：Phase2.2直接使用零电池背景initial，只有累计放行增量进入可用组件账本。T/O是不同地点独立购买的资源，不要求再为T/O附加一个x_C，因完整Pack价格已含组件内容，否则会重复计价。

这里的“Cell”是组件内容的kit等价简写。源SKU为三种`componment_battery*`，一kit含10/6/4个相应组件；源文件不能单独证明它们就是某种具体电化学规格的单颗电芯，不能把一kit、一个组件SKU单位和一个Pack直接相加。

**但没有风险前q_pre、生产/运输提前期安排或准备阶段能力约束。** 模型直接假定可以在τ前按报价取得上述已到位形态。因此它是“保护库存到位状态的采购/配置”，不是证明预生产、预运输计划在给定事前时窗可执行。r与δ可作为整体到位价代理，不能声称已逐笔核算准备加工费、路线运费和持有费。

电池分支是唯一新增第一阶段缓冲；发动机、齿轮、座椅等仍有普通库存与流，但没有对应x和资本决策。不能将电池位置结论推广到全部BOM。RSP-C电池普通库存/在途信用为0、无常规电池外生注入；零保护政策得到0 BEV，是该保护覆盖研究的已知基线，不是整个汽车网络正常运营为0。

## 4. 追索约束及物料核算

以a=(i,j)、提前期L_a、转换系数a_{a,p,c}记号，所有数量变量非负整数。

\[
\sum_pq^\omega_{a,p,t}\le C_{a,t}\gamma^\omega_{a,t},\quad
q^\omega_{a,p,t}\le U^{prod}_{a,p,t},\quad\sum_pq^\omega_{a,p,t}\le U^{group}_{a,t}.
\]

后两项仅在相应源键存在时建立。电池两弧容量均294，风险剩余比例3/4、1/2、1/4时整数有效上界220、147、73；不能把小数RHS当可发运半Pack。其他弧按源容量、品项/组上限保留。

\[
I^\omega_{n,c,t}=I^\omega_{n,c,t-1}+h_{n,c,t}+u^\omega_{n,c,t}
+\sum_{a=(i,n),p:s+L_a=t}q^\omega_{a,p,s}
-\sum_{a=(n,j),p}a_{a,p,c}q^\omega_{a,p,t}
-\sum_{g:(n,c)=(n_g,g)}y^\omega_{g,t}.
\]

q在发运/加工开始期扣原料，只在t+L_a进入目的状态。Pack生产每次严格扣10/6/4组件，Pack运输扣/加同SKU各1；车装配消耗该订单配置的完整BOM。源49条单位自关系不作为制造自耗，1:1移库来自operations。原源编译器有非整数配方、缺容量、VIN特异系数与BOM/lead gate。

零提前期弧允许同一期净额流转，当前网络无创造物料的转换循环；这是期级可行性，不是日内排程证明。上游电池lead20超出14期，且无其常规开盘库存/在途供给，所以不能靠无价电池入口替代保护资本。非电池u仅在源允许键上创建、无单独采购费用/额外逐日上限，研究因此条件于该背景，不是全BOM经济采购规划。

\[
K^\omega_0=0,\quad K^\omega_t=\lfloor\gamma^{avail}_{t,\omega}C\rfloor,\quad
A^\omega_{i,t}=b_i(K^\omega_t-K^\omega_{t-1}),\quad b=(10,6,4).
\]

floor由`0≤nC-dK≤d−1`精确表达；释放累计不降，总释放≤C。I可用与未释放占位分别核算：`I_PROD,i,t+b_i(C−K_t)≤upper_i`。其他I仅在源存在对应逐SKU键时使用上下界。没有共享立方米库容；尤其T1的BEV Pack没有源逐SKU库容上限，不能声称三个缓冲地点都有独立实测库容。没有明确t0上界行；但本冻结最大B下C≤floor(1.57×1073)=1684，最大组件物理量16840＜99999，OEM Pack的开期数量也低于其99999上限；当前域补查已有源上限不会改变最优值。预算或实例扩大须重新检查，不能无条件外推。

\[
\sum_ty^\omega_{g,t}\le |g|,\quad Q^\omega=\sum_{g,t\le d_g}y^\omega_{g,t}.
\]

严格订单聚合保留node/BOM/due/weight，交付总数限制防同一VIN重复服务，源Pack每BEV1个。迟交可以发生但不计按期目标，不存在独立backlog、延期惩罚或强制全部到期满足约束。期末存货和无关末期发运可多解，无终端残值/库存目标；不得将某个求解器末期库存当经济最优储备。

## 5. 成本、资金及下游偏好

基准`c=(1,27/19,(27/19)(1+δ))`，r另取1.30、1.57；δ∈{0,0.05,0.10,0.20}。B=rK，K=215/644/1073。成本通过最小公倍数变成整数预算行，未添加C+T+O≤K。K是T1 Pack价值等价预算，不是总保护单位上限。c_C单位kit，c_T/c_O单位Pack；B单位归一化资本，不是未换算美元。

模型没有免费购买保护资源，三个正价格与预算确实限制x；但准备工序、运输、持有、运营与报废/终端经济账没有逐项成本。Pack/kit比来自外部工程成本模型，δ是敏感性假设，不能将其称为源企业观测的边际定位费。

若δ=0，T1和OEM价格相同，OEM已绕过运输与其风险，存在物理可达性弱支配，不能据此断言OEM在现实中无条件最佳。δ>0提供资金与可达性权衡；组件更便宜也可能被选择，故并不是“全部物料免费推进下游”。这些是参数化投资比较，不是全成本最小化。

本次只读计算1,944行正式核心/恢复条件的最低成本服务最优代表：最小预算利用率为99.540809%，1,876行存在正余量，但没有一行低于90%。这不支持“预算普遍远大于实际使用资本”。原经济预算确实存在且有约束作用；服务也可能受容量/时序/到期前缀限制，不能据最优代表推断所有解的影子价格。

上述是每个条件下的最低成本服务最优代表，不等于每一个Direct解都会选最低成本。余量可能是整数不可分导致，不能仅凭有正余量判定预算无效。若未来出现较大余量，应同时检查源容量、释放与到期前缀上界，而非补造成本。

## 6. 冻结不确定集

小写γ为剩余可用/能力比例，不是事件预算Γ。Phase2.2没有Γ参数。核心s∈{1/4,1/2,3/4}、d∈{4,7,11}、统一从t1开始，一次只激活一个L1/L2/L3：27核心；另27渐进恢复；再加NR共55物理向量。ABRUPT在d+1全恢复；GRADUAL的损失依次s（至d）、2s/3、s/3、0（d+3起）。L1是新预置组件累计放行，不是V3 Cell receipts。

联合计算基准另按三个严重度份额总和3/4构造10条长期渐进候选；服务支配筛选保留003和300两条。单场景基准使用003（仅L3损失3/4），双场景基准使用003与300（仅L1损失3/4），111（三层各损失1/4）另作组合校验。不是所有55轨迹都放在同一个maximin。55个物理轨迹与16个服务等价类不同。不得把归并服务证书解释为事件样本独立性。

全部幅度、持续期、恢复为压力测试/敏感性；物理节点/容量/提前期有源数据依据，但无本案例真实事件概率校准。本轮不补证、不改参数，不增加或删除场景。

## 7. 目标层次、多解与明确反例

Direct构建代码仅`setObjective(Z,MAXIMIZE)`，未调用setObjectiveN，不是词典序多目标，也不包含准备成本+运营成本加权和。解析exact_cover以最小投入判断服务目标能否达成，再二分获得最大服务；它返回最低成本服务最优代表，但不是Direct模型新增的第二目标。

**已证实的文档—选择规则不一致：** `docs/v25_phase22_formal_experiment_freeze.md`要求最低成本后按(C,T,O)词典序固定代表，但`exact_cover.requirement`先对C取argmin，固定C后取满足服务的最少O，再用T配齐。δ=0时相同T/O价格会令该规则偏向T，不等于先最小化T的(C,T,O)词典序。

冻结`L1_S1_LONG_ABRUPT / K1 / r=27/19 / δ=0`的代表为**(304,1,0)**；同表禁T1最优代表为**(304,0,1)**，在全开模型也可行。二者服务均280，资本均5803/19≤5805/19；后者词典序更小。本次用真实冻结纯函数独立计算复核，未求解MILP。不能因原记录出自禁T1实验就否定其在允许T1时仍可行。

此反例不否定Q值、预算、BOM正确性，却阻断将单一代表中的T1/OEM分量当成唯一配置偏好的机制结论。原测试只检查最优服务、成本和代表可行，没有检查所声明的全序tie-break。必须先统一文档与实际代表规则、补测试，并报告全最优集合/严格消融证据；本审计不擅自替换代表或改正式目标。

既有Phase2.1A/2.1B已报告大量等价最优政策；Phase2.2的T1核心价值为109/972，最大171辆，指标签网格中的现有消融结果，含共享服务证书，不是独立事件频率。只比较任意两个Direct见证容易误归因；既有全最优范围和禁位置证据应优先使用。

## 8. 静态验证及证据边界

915条冻结manifest通过；5份模型代码身份通过；55条完整风险向量通过；共享x位于情景循环外；小网络显式枚举与冻结递推核对108个政策—情景值、2个最优覆盖目标；词典序反例精确成立。

另外独立重读原ZIP内12张XLSB工作表并调用不导入求解器的源编译器，确认87,059条BOM记录、49条单位自关系、28,000个原始订单和3,003个BEV/28组。用AST只加载原`load_prospective`函数，重新核验其VIN/BOM/到期日映射；电池普通期初量全为零、电池历史发运与外生入口均为零。ZIP、独立XLSB及4份上游manifest文件本身的SHA均与冻结登记一致，详情见`source_readonly_checks.json`。

从AST提取的纯函数与正式文件逐字同源，但未加载其会导入Gurobi的上游模块；显式小网络枚举是新做的无求解器检查，不伪称原35项测试重新执行。已有184固定政策匹配和6个Direct基准的状态、目标/界和整数残差仅从冻结结果重验，本次未重新优化。原日志与清单保持原字节。

解析证书已将固定政策服务化为`Q_ω=min(3003,O+h_ω,O+T+f_ω(C))`，有限集合只需取h、f的情景最小值。这说明模型仍有非平凡路径/到期损失，但在该范围不需要大型整数追索优化。算法硬门继续HOLD，不得为了实验准入改变风险造难度。

## 9. 准入状态及必须解决事项

|状态字段|判定|
|---|---|
|MODEL_BASELINE_IDENTITY|PASS|
|TWO_STAGE_NONANTICIPATIVITY|PASS|
|BUFFER_VARIABLE_VALIDITY|CONDITIONAL|
|BOM_MATERIAL_BALANCE|PASS|
|COST_AND_BUDGET_VALIDITY|CONDITIONAL|
|CAPACITY_AND_LEADTIME_VALIDITY|CONDITIONAL|
|UNCERTAINTY_SEMANTICS|PASS|
|OBJECTIVE_VALIDITY|CONDITIONAL|
|MULTIPLE_OPTIMA_RISK|BLOCK|
|OVERALL_MODEL_AUDIT|BLOCK|

用户要求各字段仅PASS/CONDITIONAL/BLOCK，同时又给总体GO。本报告采用三态，另以JSON的GO=false和buffer_mechanism_experiment_admission表示准入，不将BLOCK写成GO。

**已确认事实**：唯一冻结基线、共同事前x、可依完整风险轨迹调整的追索、kit/Pack单位和BOM、资本行、源容量/固定提前期、有限压力集、单目标最坏服务。**尚未确认**：风险前实际产运可实施性、逐项完整经济成本、真实定位溢价、唯一位置偏好与全风险现实代表性。

**必须解决后再准入**：I01代表选取文档/代码不一致；I02明确研究是预定位状态采购还是风险前调度；I03明确是资金约束服务配置还是总成本库存优化；I04为位置结论提供全最优集合或统一选择与反事实规则。不能临时补成本、改加权目标或改风险来绕过问题。

**可保持不变**：主maximin服务结构、共同x、floor放行、BOM/物料平衡、当前预算域的容量/提前期、整数追索与冻结风险数据。未发现需要为修复主物料守恒而改代码的证据。

**是否进入缓冲机制实验：不予无条件准入，OVERALL=BLOCK。** 该阻断针对研究声明与位置归因/经济语义的未解决问题，不是把模型判为不可行。解决上述问题、另行复审后才能决定实验范围；本轮结束等待审查，不执行任何新实验。

## 10. 原始代码定位

- [artifacts/v25_phase22_20261110_222857/direct_diagnostics.py:36](<REPOSITORY_ROOT>/artifacts/v25_phase22_20261110_222857/direct_diagnostics.py:36)

- [artifacts/v25_phase22_20261110_222857/direct_diagnostics.py:65](<REPOSITORY_ROOT>/artifacts/v25_phase22_20261110_222857/direct_diagnostics.py:65)

- [src/prefab_v25/model.py:22](<REPOSITORY_ROOT>/src/prefab_v25/model.py:22)

- [src/prefab_v25/source.py:68](<REPOSITORY_ROOT>/src/prefab_v25/source.py:68)

- [artifacts/v25_phase21_20261110_212532/run_diagnostics.py:37](<REPOSITORY_ROOT>/artifacts/v25_phase21_20261110_212532/run_diagnostics.py:37)

- [artifacts/v25_phase22_20261110_222857/design.py:42](<REPOSITORY_ROOT>/artifacts/v25_phase22_20261110_222857/design.py:42)

- [artifacts/v25_phase22_20261110_222857/design.py:162](<REPOSITORY_ROOT>/artifacts/v25_phase22_20261110_222857/design.py:162)

- [artifacts/v25_phase22_20261110_222857/design.py:181](<REPOSITORY_ROOT>/artifacts/v25_phase22_20261110_222857/design.py:181)

逐模块KEEP/MODIFY/ADD/DROP审查见model_constraint_audit.csv；变量追溯见variable_equation_code_traceability.csv；状态语义与未决问题分别见buffer_state_semantics.csv、unresolved_model_issues.csv。ADD/MODIFY是建议，不代表已实施。目录JSON保存输入哈希与静态结果，未覆盖其他审计材料。

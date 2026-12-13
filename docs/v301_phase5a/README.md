# V3.0.1 Phase 5A · Case B 机制识别及 5B 候选协议

2026-12-13。独立基线 9a7909bb1c2e5cbadac4fe228a867bfb3c0b7bde，分支 codex/v301-phase5a-mechanism-identification。沿用 [V3.0 修订](../V3.0_math_revision_and_parameter_sources.md)、[Phase 2 日终公式](../v301_phase2/V301_PHASE2_FORMULA_CONVENTION.json)、[双案例设计](../dual_case_mechanism_identification_design_v1.md)及 [Phase 3 Direct](../../src/prefab_v301/direct_milp.py)。[G1](../v301_phase4a/README.md)与[G2](../v301_phase4b/README.md)历史授权已关闭，未重跑。[解析证明、枚举和嵌入](benchmark.md) · [完整测试日志](tests.txt)。

## 1. 控制对象及实现边界

[输入](../../src/prefab_v301/mechanism/inputs.py) 由 OPEN 派生同一实例，域仅限制0⁻的保护性在手。$g=\sum_{s\in G}I^{pre}_{0s}$，$m=\sum_{s\in M}I^{pre}_{0s}$。完整 B 的 G 在 U/T，模块在 T/O，受限见证取其 T 子集。初存和历史到货在 POST 另入账，未完成活动由合法启动集合排除。P1 要 m=0，P2 要 g=0，P3 两者各至少1，OPEN 自由，ZERO 同时为0且每个 PRE 启动量均固定0。单位守恒、无丢弃、PRE 只形成这些物料，因此零终端对应零采购及转换。P1、P2 共用该点，OPEN 恰为三者并。物理不可行需有不可行证明，超时和未闭合均为 UNRESOLVED。

[模型接口](../../src/prefab_v301/mechanism/models.py) 只构建矩阵。build(data, env, mode, physical, labels) 的两种用法如下。

- 相同物理政策时，两个模式传入同一完整 physical（shared_keys(d,False) 的所有 PRE 启动和逐日库存，显式含0）。固定用途模式此处不传 labels，允许联合事前选择。另行重配比较时，两端均不传 physical 或 labels。固定份额不足以替代这两类对照。
- ADAPTIVE_USE 保留原 POST。FIXED_USE 在每个来源节点 $s=U,T$ 设公共整数标签 $l_{sA}+l_{sB}=I^{pre}_{0,sG}$，不带情景下标。每情景追踪标签发运 $f_{pt}$ 与加工 $c_{pt}$，$\sum_p f_{pt}\le x^{UT}_t,\ c_{pt}\le x^{make,p}_t$。从标签初值起，U 逐日减 f，T 逐日加前日 f 减 c。各标签余额非负，和不超过该节点当日 G 物理余额。标签可留存。两账相减得到非负普通库存、普通运输和普通加工，故普通件或新购件可以独立服务，不能凭混池释放已承诺标签。标签只解释既有活动，不重复扣资源、收费或计库存。限定 Case B 单位 G 路径，异构路径须另证。
- scenario(data,env,mode,policy,w,metric,evidence) 固定全部 PRE 和适用标签，在原面板身份下只保留 w 的追索。日资源和跨期合同余额由全部启动量唯一决定，未设其他可转移状态。Q 最大化该情景 OTD；D_lex 在 OTD 等于认证 Q 下最小 BD；D_robust 在 OTD 至少为认证鲁棒一级值下最小 BD。Evidence 为已外部验收的整数值及界的输入约定，校验任务、OPTIMAL、值界一致，不能取代原始日志和解向量验收。Q 证据用返回模型 identity，鲁棒门槛证据任务为 semantic_hash([policy_id(data,mode,policy),"robust_L1"])，须由联合认证后绑定同一政策。测试模拟值不得作为正式凭证。
- 固定共同决策后若各情景可行且追索为笛卡尔积，可分别拼接使各情景达 Q 的解，故给定政策的一级值为其最小值。在同一个一级门槛下分别拼接最小 BD 解同理。于是对联合前两层最优政策分别等于 $z_1^*,z_2^*$。reconcile 逐情景核验三项及两个等式。若标签未锁、存在跨情景追索耦合或情景不可行，不能直接使用。D_lex 的可行域较小，例如抽象可行绩效集分别为 {(1,3)} 和 {(2,5),(1,2)}，鲁棒锁1时最坏 BD 为3，逐情景词典序最坏 BD 为5。此例只演示逻辑；G2 START 名义轨迹也说明联合解不保证各自最优。排序只能取独立认证 Q，原轨迹保留 FEASIBLE_TRACE_NOT_EXACT_Q。

## 2. 最优面和费用

extremum 在新联合模型传入已认证前缀，任务哈希为 semantic_hash([d.identity,"level",此前整数值列表])。锁 z、再锁 b、再锁成本整数刻度（除 d.scale 得标准单位），分别对应 OTD 至少达标、BD 不超过门槛及费用相等。每次对 g、m 或指定节点物料单独最小化或最大化。端点不证明笛卡尔积可行，特定联合点要另作同面可行性认证。不得在逐情景模型上解释联合最优面。

classify(results,level) 比较同面板已认证元组的前1、2、3项，排序键为负 OTD、正 BD、正 PRE。若 OPEN 和三个域都不可行且 ZERO 不可行，返回 INFEASIBLE。缺项、域并与 OPEN 不符或零点违反包含关系均 UNRESOLVED。ZERO 达标优先标 ZERO_PROTECTION_OPTIMAL，只表示零点存在，另查最大 g、m 或 P3 是否共优。否则仅 P1、仅 P2、仅 P3 匹配 OPEN 依次为 PURE_GENERIC_STRICT、PURE_DEDICATED_STRICT、MIXED_STRICT，至少两域为 MULTIPLE_OPTIMAL_FORMS。形态唯一不推出库存向量或轨迹唯一。受限 ZERO 无任何 G 或模块可用，两订单各4件在日2至7共欠 $8\times6=48$ 车辆日，故元组 (0,48,0)，无需重复求解。

[费用](../../src/prefab_v301/mechanism/costs.py) 对已回放的完整整数向量分账。PRE 按启动计采购、加工、运输，负日日终计持有；POST 逐情景按同类实际活动和0至7日收盘另记，终装单列。标签、在途、模块价值不重复收费。PRE 为合成单位。POST 无已核准价格，缺价分项和合计为 NULL，不能从 PRE 自动移植。外部费率要求标注来源且使用非负整数或有理数。持有含普通库存，增量解释还需同口径基准。返回轨迹费用不等于固定服务保障下最小运营费用，后者需另锁完整政策、OTD 下界和 BD 上界后逐情景另求，不改变三级主目标。企业校准仍 BLOCK。

## 3. Phase 5B 候选协议（未授权）

[清单](../../experiments/configs/v301_phase5b_manifest.json) 由 [plan.py](../../src/prefab_v301/mechanism/plan.py) 生成，绑定源文件、配置及输入身份。每个 k 从0到4，依 P1、P2、P3、OPEN 建独立 ADAPTIVE_USE 实例。每例按 L1 最大最坏 OTD、L2 固定实证 L1 最小最坏 BD、L3 再固定实证 L2 最小 PRE。每个情景必须同一追索同时满足两锁，BD 按交付后日末余额从到期日算到 H−1。预期一级值只在求得后比较，不写入模型。对照20个一级结果只需20次；按完整三级协议计划60次，上限60，不含重试。OPEN 虽可由并集推导，保留作为独立交叉检验。

|独立类别|首批调用|若后续获批的独立范围|
|---|---:|---|
|固定政策逐情景|0|每个选定 x 两情景先各求 Q，再各求 D_lex；当 Q 等于一级门槛时复用相同最优值及其等价证明，否则另求 D_robust。前两层已认证时至少一个情景命中，故每 x 4–5 次。|
|多重最优|0|复用三域及零点判形态。若需范围，每个 OPEN 每层 g,m 上下界4次，T 三个坐标最多再6次，能由已有证书推得的端点免求。|
|最低 POST 费用|0|费率齐备后每个固定 x 每情景1次，分别报告，未给概率不算期望。|
|用途反事实|0|选定一个 OPEN 自适应政策时，固定同 PRE 优化标签与完全重配 FIXED_USE 各3次，自适应对照复用；其余干预另审。|

后续须先审阅日3恢复、START、T 限定及任务身份，另建独立一次性授权和执行控制。旧 Phase 3 Stages 依赖预设三级答案和原始身份，不得直接用于未知二三级值或绕开校验。建议沿用 G2 单线程、Seed 0、30秒、软1/硬2 GB 求解器限制、双 gap 0、可行性1e−8、整性1e−9。每次预占后留存矩阵、参数、原始日志、界、解和前驱摘要。要求 OPTIMAL、原始值界与整数回代一致、预算与物料逐行零残差、独立事件回放、一级解析对照及锁验证，失败立即停止。无授权不得调用。未知层不得伪造预期值。

## 4. 静态验收

PowerShell 在仓库根设置 PYTHONPATH 指向 src、PYTHONUTF8=1、PYTEST_DISABLE_PLUGIN_AUTOLOAD=1，运行 python -B -m pytest -p no:cacheprovider -v --tb=short 并传入 tests/test_v301*.py 展开的全部路径。123通过（104旧、19新增），0失败、0跳过。真实矩阵构建和回代，实际 optimize 0。策略、双用途、固定评价和最优面接口通过静态测试；POST 核算有条件；解析证明与网格一致；受限嵌入通过静态检查。未验证数值全局最优、完整 B 优势、企业适用性或原创性。停止于人工审阅。

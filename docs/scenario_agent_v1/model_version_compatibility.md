# V3 历史标签与 V3.3 结构兼容性

日期：2026-11-23。R=`<REPOSITORY_ROOT>`，当前HEAD `02143f46cab6e6a173a0f495e21b20d21311096f`。W=`<USER_HOME>/.codex/worktrees/prefab-gate4-mechanisms/prefab-bom-robust`，HEAD `72cdb361247dc5aa094a2e6eb559314084fecad5`，作为本次明确选定的V3.3对照版本。没有泛指所有V3.3变体都相同。

## 1. 结论

**共享源数据与底层编译网络可关联；有效库存约束、第一阶段、风险目录、窗口和目标不可混用。** 576条标签必须绑定V3历史模型身份，不能套用V3.3的库存可行域、准备政策或恢复期特征。

本次静态复算没有导入gurobipy、没有创建Env/Model，也没有运行任何求解。用AST仅加载data.py的数据类、source.py的integer/compile_network、base.py的Base/operation_recipes/source_base，排除求解器与包间导入，分别执行R/W纯数据编译。跨模块数据类使用字段规范表示比较，不用类身份相等代替数值比较。

## 2. 来源哈希与底层字段

原数据ZIP位于`E:/文献阅读/论文写作/prefab/数据/Data for Optimisation model for multi-item multi-echelon supply chains with nested multi-level products.zip`。

| 对象 | R与W检查结果 |
|---|---|
| ZIP实读SHA-256 | dec8343a2c63f434452efc3e9ec31fac2f81f508b77baeb9a80b3b8035595ed5 |
| XLSB实读SHA-256 | 1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e；与两侧SOURCE_SHA256一致 |
| src/prefab_v25/source.py | 两侧字节相同：c85d305dd3fb04e7ef3c5d8b650557036b7af519368764d1332a9bb8cbc9b21b |
| src/prefab_v25/data.py | 两侧字节相同：f1a9601c7ff2ecad262524c6003d3238c36b880cc04d51cb15f5ff31732e0cc4 |
| src/prefab_v3/base.py | 两侧字节相同：46dce2984d728f537ee17af89411c45fd1f0d864998ccbe57c00eb2d0402646f；R/artifacts/v3_phase30_20261111_104032/sha256_manifest.csv同值 |

从同一XLSB分别纯数据编译后，以下字段逐项规范表示完全一致：Network.arcs（含每弧端点、lead、capacity、recipes）、groups（含订单、due、BOM）、initial、historical、external、product_caps、group_caps、inventory_bounds、periods、source_sha256。

**Network.nodes检查结果：该属性不存在。** R/W的Network类只保存arcs、groups等字段，原12个地点在XLSB.nodes中；应以该表作为nodes输出来源，并核验弧端点。不能引用一个实际不存在的属性作为证据。

## 3. “12节点、11弧、91状态”的确切含义

| 数量 | 静态复算结果 | 可关联范围 |
|---|---|---|
| 地点 | 12个原nodes行 | R/W物理拓扑共同身份 |
| 物理弧 | 11条，逐弧lead、原14期容量相同 | V3原日历61–74可共享；不含V3.3尾期扩展 |
| 原始SKU/VIN | 28049个，49个非car | 原始ID/类别和BOM系数可共享 |
| 原始BOM | 87059行，49条自身约定 | 编译时排除制造自环，按operations恢复运输1:1 |
| cohort产品 | 1286组+49个非car=1335个 | 按due/BOM内容签名关联，避免生成ID顺序依赖 |
| 编译recipe | 1377个(arc,output)、3979投入项 | 两侧底层相同；Recovery额外晚交家族另建 |
| Network.state_keys | 1421 | 包含1286个car状态、44个外部源状态和91个内部非car状态 |
| 原始库存行/库存界 | 82 | 不是91条实测库存，也不是1421条实测库存 |
| V3.3候选准备状态 | 91 | 与V3底层state_keys去除car和external后的集合一致；**不代表V3允许在91个位置投资** |

91的集合规则在W/experiments/v31_gate1_gate2b_certification/source_preflight.py:audit_source有明确断言，本次按同规则独立计数得到91。V3.3 numerical_certification.py:identities还通过外部Gate0工作簿映射状态；本次未重跑该入口（它会读环境/求解器信息），因此没有把静态集合相等宣称为新的Gate0/Gate2数值认证。

9个没有原始库存行的内部状态：T1电池包1个；seat-supplier_inv四种座椅；OEM zp7四种座椅。编译器将这些状态开盘库存默认设0。V3的base.add_block对OEM座椅显式UB=0；其余缺失库存界状态没有同一条原始库存上界。V3.3则另行定义准备期技术界、共享OEM座椅池和运营库存界，不能继承为相同库存规则。

## 4. 有效模型差异矩阵

| 项目 | V3：576条A/B标签口径 | V3.3：选定W版本 | 是否能直接共享特征 |
|---|---|---|---|
| 底层配方/BOM消耗 | 完整source_base，Pack10/6/4、座椅1:1 | 同source_base；另将同BOM晚交cohort合并为late families | 原始配方可；late家族特征不可 |
| 产能 | 61–74期原capacity_at_arc，风险后整数有效量 | Recovery.nominal在61–97循环重复原14期；准备阶段使用stationary_capacities | 原61–74日历可；均值/尾期必须版本化 |
| 提前期 | 原弧lead | 仍为相同lead；最长lead决定恢复尾窗 | 每弧lead可；到期可达覆盖必须用各自窗口重算 |
| 历史在途 | initial_flows按arrival=dispatch+lead，仅保留61–74 | Recovery重新在61–97取到货，可能包含原窗外到货 | 原发运行可；窗内到货总量不可混用 |
| 初始库存 | 原t60库存+三种保护政策注入；缺项默认0 | 同原始基底+准备期共同形成的91状态库存 | 原基底可；总可用库存和政策不相同 |
| 第一阶段 | 三个整数x_C,x_T,x_O，预算17388/19，成本(1,27/19,297/190) | H=23、alpha=1/2准备过程，91个终态和共同开盘，USD资本约束；delta=1/2共享座椅池 | 三维x不可当91维准备向量；预算单位不可互转假设 |
| OEM座椅库存 | 每SKU运营库存UB=0 | 共享池可非零，pool=int(delta×2000)，并有准备/运营界 | 不可用V3.3库存池暴露量关联V3 Q |
| 订单/窗口 | 28000 VIN，due61–74；目标只计按期 | 相同due/原订单，扩展恢复75–97期 | 订单和due可；恢复轨迹不可 |
| 目标 | max最坏准时交付，固定x的Oracle为max服务 | lexicographic：服务max→积压min→经济成本min | 服务字段需保持条件；不能共享积压/经济标签 |
| 风险强度 | severity是损失比例，ABRUPT；含固定收货风险 | availability是保留比例，恢复两步；11/51正式场景 | 统一loss=1−availability后才可比较定义；目录/有效RHS仍不同 |
| 允许外部供给 | 源节点资格及原窗口模型约束 | Operation/Recovery按内部91状态平衡，源输入作为来源流，不同变量和边界写法 | 资格图可；求解可行域不可直接视同 |

关键代码位置：R/src/prefab_v3/base.py:add_block；R/src/prefab_v3/plain_ccg.py:build_master/generate；R/artifacts/v3_phase31r_20261111_202237/run_matrix.py:data_for；W/experiments/v321_gate3_direct_de/network.py:Operation；W/experiments/v32_gate2c_joint_preparedness/run_gate2c.py:prepare；W/experiments/v33_gate36_recovery_objective/recovery.py:Recovery；W/experiments/v33_gate4a_plain_ccg/common.py:frozen_inputs；W/experiments/configs/v33_formal_risk_protocol.json。

特别注意：原source_base相等，不等于调用它的add_block和Recovery.add_recovery约束矩阵相等。本次没有运行Gurobi或重新建立模型矩阵；结论仅涵盖纯数据结构和已读代码的语义差异。

## 5. 576条标签的安全关联白名单

可关联：原node/arc/sku身份，产品组，原BOM投入系数，原lead，61–74原容量/流量上限，原库存/在途（保留来源与默认标志），原due/cohort配置；以及按**V3**政策、窗口与原风险profile计算的结构暴露特征。

必须来自历史同run/round：x_C/x_T/x_O、预算余量、active set、UB及查询前LB。禁止借用V3.3准备政策补齐V3状态。首轮LB仍null+initialized=false，不能从本轮Oracle完成后的lower读取预测输入。

不允许关联：V3.3的91维自由库存决策、OEM座椅池、准备可达量、75–97到货/容量、late families、积压和成本，或其他优化解实际流量。相同XLSB只能提供源身份，不能覆盖这些版本边界。

本次重新从原capacity表、initial_flows和raw_events按V3规则复算全部40个风险签名：40/40与rhs_equivalence_audit.csv哈希一致，且与risk_pattern_signature.csv中的有效数量逐项一致；实际38个不同签名。A84+B492查询的场景名576/576均可关联到该目录。这为V3特征转换提供直接证据，但不把目录扩展为40个独立风险实例。

## 6. 转换准入

**可进入限定V3口径的正式数据转换。** 需在新输出目录记录model_instance_id、源XLSB/代码/风险目录哈希，逐行保存来源。转换验收应满足12地点、11弧/154弧期、1377配方/3979投入项、40名称/38RHS，以及576条查询无丢失、无错误多对多扩张。尚不批准用V3.3运营/准备特征与V3标签混合构造同一训练矩阵。

这项准入仅是审计结论；本次不执行CSV转换、不导出训练集、不训练模型，也不创建或运行求解器。

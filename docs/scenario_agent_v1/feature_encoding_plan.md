# Scenario Agent V1 特征编码与风险表设计

日期：2026-11-23。仓库R=`<REPOSITORY_ROOT>`。本文件设计scenario_features.csv及编码方案；未生成CSV、最终训练集或模型。

## 1. 风险输入的真实结构

读取R/artifacts/v3_phase32b_20261111_214914下两文件：

| 文件 | SHA-256 | 实读情况 |
|---|---|---|
| risk_pattern_signature.csv | 5d4355fdabbaf0feb5715bfd9245041473316153bfc4e230b66daf2b79527338 | 40行；静态风险与BOM可达性签名 |
| rhs_equivalence_audit.csv | f1728761a3973fb31e4d485a820264fa252dd0483867a571533871d369eda693 | 40行、38种effective_rhs_sha256，单元格无缺失 |

两表均以scenario名称唯一关联；ES与DE_ENGINE_61同RHS，GS与DE_GEAR_61同RHS。保留alias→representative映射，目标训练和切分按有效RHS防止泄漏。NR为合法名义情景，raw_events=[]、changed_rows=0；它的空event字段与未记录数据要区分。

raw_events明确给(resource,start,duration,severity)元组。资源有B_RECEIPT、B_PROD、B_SHIP、ENGINE、GEAR、SEAT六类；强度为损失1/4、1/2、3/4，持续1/4/7/11期，开始61–68，恢复均ABRUPT。联合场景多个事件必须逐资源解析，不能把`1/2|1/2`直接转float或只取第一个值。

资源映射：

| 风险资源 | 作用位置 | 类型 |
|---|---|---|
| B_RECEIPT | battery-supplier_prod的三种电芯到货 | fixed_receipt_loss |
| B_PROD | battery-supplier_prod→battery-supplier_inv | production_capacity_loss |
| B_SHIP | battery-supplier_inv→zp7 | transport_capacity_loss |
| ENGINE | engine-supplier_prod→engine-supplier_inv | production_capacity_loss |
| GEAR | gear-supplier_inv→zp7 | transport_capacity_loss |
| SEAT | seat-supplier_inv→zp7 | transport_capacity_loss |

有效RHS签名JSON保存的是变化行的**整数有效数量**，不是availability百分比。capacity键为(kind,origin,destination,t)，receipt键为(kind,node,SKU,t)。本次用原XLSB容量、历史发运推导到货和raw_events复算，40/40签名及SHA匹配。注意V3.3的SEAT_PROD与本目录SEAT不是同一受扰资产。

样例：DE_ENGINE_61有ENGINE和SEAT的t61容量各1050；B_RECEIPT_1在t66三种电芯到货变为4735、2841、1894；NR为空变化集。cell物理数量不能直接加到Pack产能损失。

## 2. scenario_features.csv设计

粒度为(model_instance_id,risk_catalog_id,scenario_id)一个静态场景名称，V3预期40行；去重视图38行。576条动态查询是通过外键关联后的另一张表，不能把静态场景表错误重复成576个“独立场景”。

| 列族/示例 | 类型 | 编码、单位和来源 |
|---|---|---|
| model_instance_id、risk_catalog_id、scenario_id、representative_id、effective_rhs_sha256 | ID string | 只关联，不作为连续数值；保存source文件哈希及row |
| is_nominal、event_count、changed_rhs_rows | bool/int | raw_events及changed_rows；NR确认为0而非插补 |
| has_B_RECEIPT、has_B_PROD、has_B_SHIP、has_ENGINE、has_GEAR、has_SEAT | bool | 六资源multi-hot；同一场景可多个1 |
| branch_BATTERY、branch_ENGINE、branch_GEAR、branch_SEAT | bool | branches拆集合，multi-hot |
| severity_loss_{resource} | nullable number | 先Fraction读取再float编码；0–1损失比例 |
| start_offset_{resource} | nullable int/期 | start−61；源start另存 |
| duration_{resource} | nullable int/期 | 保留每资源事件，不能不加说明求平均 |
| has_event_{resource}、missing_{field} | bool | 无事件和记录缺失分开；无事件参数NULL，并用has_event表示不适用 |
| recovery_type | category | ABRUPT；本目录恒定，留元数据，不提供虚假判别信息 |
| capacity_loss_rate_{resource,t} | nullable number | (nominal−effective)/nominal；nominal=0时NULL+zero_nominal标志 |
| effective_capacity_{resource,t} | nullable int | 对应弧输出单位/期；同资源的14期向量或峰值/累计摘要 |
| receipt_loss_{sku,t} | nullable int | 对应电芯SKU单位，按SKU保留或严格按10/6/4套件等价换算 |
| reachable_vins、ancestor_vins、reachable_configs | int | 读取V3结构暴露签名；不是实际受损数量 |
| due_61…due_74、min_due、max_due | bool/nullable int | due_groups表示可达截止期集合，multi-hot；没有记录各期受影响VIN数量时不能假造 |
| first_delivery_reachable | nullable int/期 | V3原窗口结构最早到达期 |
| reachable_non_vin_count、graph_depth、affected_arc_degree | int | 原BOM/图派生；定义和代码版本固定 |
| affected_inventory_{group/sku} | nullable number | 静态基底与政策注入分开；未定义暴露公式时NULL，不声称现有字段 |

动态训练记录另关联iteration、policy、active set、预算、UB、查询前LB；单位及键遵循R/scenario_data_schema.md。不要在静态scenario_features.csv存某轮最终Oracle目标或时间。

## 3. 所有字段的编码分类

### A 连续/有序数值

数量类：capacity_c_ijt、planned_flow、BOM个体消耗系数、operation投入产出数量、demand、initial_inventory、safety_stock、max_inventory、initial_flow。须带SKU/组单位，不能横跨单位求总和。原float值经整数校验后存int；ML矩阵可转float64。

时间类：period、lead、start、duration和first_delivery_reachable，使用整数期及相对窗口偏移。ID中出现的数字不属于该类。severity是损失比例，availability是保留比例，关系为loss=1−availability；按字段语义转，不能只按数值范围猜。

数值量纲不同可在训练split内拟合标准化；Ridge通常需要标准化数值，GB可直接使用原尺度。标准化参数不得用全数据拟合。常量列（size全0、alpha全0、recovery全ABRUPT等）仅留来源，可从模型输入剔除。

### B 类别与集合

group_g、input/output_product_group、node_role、edge_type、disruption_type用固定词表one-hot；六风险资源、BOM分支和due_groups用multi-hot。alpha、beta属于操作规则而非连续强度，本数据beta0/1可作为规则flag。未知类别另设unknown，避免编号大小形成伪距离。

单网络下node_id/arc_id即使one-hot也只可能记忆位置；建议先使用经核验的资源类别、角色、lead和结构聚合。若做同网络位置one-hot实验，须明确其不能泛化到新网络。避免对28000个VIN做one-hot；cohort/config用结构摘要而非目标编码。

### C 仅作为ID/关联

product_p（含数字VIN）、mother、child、node_n、starting_node_i、ending_node_j、scenario_id、effective_rhs_sha256、cohort_id、配置hash、run_id、iteration_key、oracle_call_id、log_path和来源行号仅供关联/追溯。不能把VIN64001、场景编号或哈希转成连续变量。iteration序号可作为已知算法进度的单独数值特征，但其联合键仍是ID。

### D 图与结构聚合

network_nodes.csv、network_edges.csv、bom_recipes.csv的完整结构设计见bom_graph_mapping.md。Ridge/GB采用degree、到装配lead、配置/截止期覆盖、同SKU/同资源容量摘要、库存位置及按recipe换算的可解释特征。图结构本体不平铺成像素，也不将BOM全部ID编号向量当有序特征。

未来GNN保留物理节点/弧、(node,SKU)状态、操作/配方超边、数量系数、due和风险逐期mask。共享容量弧通过共同资源节点表达；多投入AND约束用operation节点表达。无需现在实现GNN。

### E 缺失与不适用

原XLSB使用区域无空单元格，但在关系层仍有缺项：9个内部状态无原库存行，某些SKU/期无额外flow cap，成本不存在。区分`raw_present`、`model_default_zero`、`not_applicable`、`unknown`；模型约定默认0不能改写为原始观测0。

risk_pattern_signature中branches/resources/start/duration/severity、reachable_non_vin_items、due_groups、first_delivery_reachable、reachable_cohort_ids各有一个空值，对应NR；用raw_events=[]确认不适用。NR的事件数/变化行数确为0，但“最早受扰到达期”仍NULL。首轮查询前LB未知保留NULL+initialized=false。

Ridge不能直接吃NULL：先冻结语义与split，再设计训练折内插补和缺失指示，允许算法内部基准值但原数据保持NULL。普通GradientBoostingRegressor同样通常需预处理；不要因名称含GB就假设支持NULL。具体后续实现应按选定库版本确认，当前不选择或运行模型。

### F 单位与转换

电芯10/6/4一套能形成1个Pack；该换算只对同一政策位置、同一可用时点的完整成套物料成立。不能把三种电芯总数除20视作任意情况下可生产Pack；应计算min(floor(q1/10),floor(q2/6),floor(q3/4))，并声明它是物料套件上限，未计产能/lead。

V3 x_C是套件数，x_T/x_O是Pack数；原SKU库存单位另存。V3预算是规范化投资单位，V3.3预算为USD/cent；不得直接相加或由同XLSB推定汇率。只有有来源的货币转换才允许，当前原Excel没有价格。

max_flow缺失额外上限保留NULL+has_cap=false；capacity_at_arc原值0保留0。比率分母0保留NULL，不进行无依据平滑。对时间采用period，外部协议确认一天一期时再标day。

## 4. 第一版矩阵与信息时刻

推荐先使用六资源multi-hot、每资源severity/start/duration、逐资源容量损失摘要、V3可达VIN/配置/截止期覆盖，再加历史同轮policy、预算余量、active count、Master UB和进入轮次LB标志。Ridge是线性基线，GB可表达政策与风险时序交互；两者共享固定输入和按(policy,RHS)分组的切分。

所有特征必须在Oracle前可知。不能输入本轮Q、oracle_runtime、node_count、worst_ties、added_scenario、本轮事后lower、最终解的实际产能使用或缺货轨迹。即使记录中有这些列，也只做label/审计指标。

## 5. 转换验收标准与结论

可以推进**V3专属、可追溯的转换实现**。验收须包含：源哈希匹配；12表行/键计数；BOM49自身行分类；12地点/11弧/154弧期；所有recipe系数复算；40风险名称/38签名；ES/GS正确映射；576查询一对一关联；不把322条首轮LB补成事后信息；训练测试无同(policy,RHS)泄漏。

当前没有可以完全弃用的原始工作表：12表对模型身份或约束均有作用；但ID、常量、约束来源与学习特征须按上文取舍。成本、风险和Oracle不在原Excel，应关联独立来源。V3/V3.3只共享已核验的静态来源结构，不共享有效库存/窗口/目标语义。正式转换是下一阶段工作，本次停在报告和设计。

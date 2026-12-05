# 原始 XLSB 全工作表审计

审计日期：2026-11-23。仓库 R=`<REPOSITORY_ROOT>`。本次以 pyxlsb 只读读取ZIP内XLSB，不执行宏、不修改Excel、不生成训练集、不导入或启动Gurobi。

## 1. 原始身份与口径

- ZIP：`E:/文献阅读/论文写作/prefab/数据/Data for Optimisation model for multi-item multi-echelon supply chains with nested multi-level products.zip`
- ZIP SHA-256：`dec8343a2c63f434452efc3e9ec31fac2f81f508b77baeb9a80b3b8035595ed5`
- 成员：`Data for Optimisation model for multi-item multi-echelon supply chains with nested multi-level products/2020_dataset_OfAutomotiveProductionNetwork.xlsb`
- XLSB SHA-256：`1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e`，与 `src/prefab_v25/source.py:SOURCE_SHA256` 一致。
- 读取12张工作表全部有效单元格，首行为列名。下表“数据行”不含表头，“总行”含表头；列数为实际使用列，不把Excel最大列数计入。
- pyxlsb把所有数值读为float；本次逐列检查均为精确整数值，可先校验再转int。数字样式的VIN（如64001）原值是字符串，保留字符串。

| 工作表 | 数据行 | 总行 | 列 | 整行重复 | 候选键重复 | 分类及使用 |
|---|---:|---:|---:|---:|---:|---|
| products | 28049 | 28050 | 3 | 0 | 0 | 物料/产品主数据；必需：SKU、产品组与单位关联；size全0仅校验 |
| nodes | 12 | 13 | 1 | 0 | 0 | 网络地点主数据；必需：物理节点全集；不直接当连续特征 |
| nodes_inflow | 44 | 45 | 2 | 0 | 0 | 外部供给资格；必需：限定外生补货入口；不是实际补货量 |
| arcs | 11 | 12 | 4 | 0 | 0 | 生产/运输连接；必需：弧和提前期 |
| capacity_at_arc | 154 | 155 | 4 | 0 | 0 | 弧期产能；必需：真实逐期容量 |
| max_flow_product_per_arc | 365 | 366 | 5 | 0 | 0 | SKU流量上限；必需：约束；planned_flow为上限，不是执行量 |
| max_flow_group_per_arc | 20 | 21 | 5 | 0 | 0 | 产品组流量上限；必需：约束；不与弧容量简单相加 |
| operations | 15 | 16 | 7 | 0 | 0 | 加工/搬运投入产出规则；必需：与BOM共同编译recipe |
| BOM | 87059 | 87060 | 3 | 0 | 0 | 产品配置与物料依赖；必需：父子关系；处理49条自身关系 |
| demands | 28000 | 28001 | 4 | 0 | 0 | 订单及到期需求；必需：VIN与截止期 |
| initial_inventories | 82 | 83 | 6 | 0 | 0 | 开盘库存及库存界；必需：82行，不能替代91个状态全集 |
| initial_flows | 117 | 118 | 5 | 0 | 0 | 历史发运/在途；必需：按发运期+提前期恢复到货 |

全部12表在已使用矩形内均无NULL/空字符串，全部候选键无重复。该结论仅针对原表单元格：跨表缺少某个(node,SKU)行，不代表对应属性已完整记录。BOM父/子多次出现是关系表的正常重复值，不能删除。

本次核验BOM父子SKU、订单节点/SKU和四张弧引用表的弧外键，未发现无效引用。没有成本或价格工作表；后续模型的估值、预算、持有费来自外部协议，不能称为Excel实测字段。

## 2. 逐表字段、类型和前5行

类型按读取结果报告，同时给出建议语义。单位是代码/表名支持的模型解释；原XLSB没有单位字典，不为其补造货币、重量或时间物理单位。

### products

物料/产品主数据。必需：SKU、产品组与单位关联；size全0仅校验。候选主键：`product_p`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| product_p | str→string | 0 | 28049 | — | SKU/VIN标识（字符串） |
| group_g | str→string | 0 | 7 | — | 产品组类别，无量纲 |
| transportation_size_s | float→int（已验证无小数） | 0 | 1 | 0–0 | 运输尺寸参数；原表未声明物理单位，全0，不推断kg/m³ |

原顺序前5条数据（非表头）：

| product_p | group_g | transportation_size_s |
| --- | --- | --- |
| 64001 | car | 0 |
| 64002 | car | 0 |
| 64003 | car | 0 |
| 64004 | car | 0 |
| 64005 | car | 0 |

### nodes

网络地点主数据。必需：物理节点全集；不直接当连续特征。候选主键：`node_n`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| node_n | str→string | 0 | 12 | — | 地点标识 |

原顺序前5条数据（非表头）：

| node_n |
| --- |
| zp7 |
| zp8 |
| seat-supplier_inv |
| seat-supplier_prod |
| seat-supplier_trans |

### nodes_inflow

外部供给资格。必需：限定外生补货入口；不是实际补货量。候选主键：`node_n, product_p`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| node_n | str→string | 0 | 4 | — | 地点标识 |
| product_p | str→string | 0 | 44 | — | SKU/VIN标识（字符串） |

原顺序前5条数据（非表头）：

| node_n | product_p |
| --- | --- |
| engine-supplier_prod | DN4 |
| engine-supplier_prod | DG6 |
| engine-supplier_prod | DK8 |
| engine-supplier_prod | DG8 |
| engine-supplier_prod | D33 |

### arcs

生产/运输连接。必需：弧和提前期。候选主键：`starting_node_i, ending_node_j`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| starting_node_i | str→string | 0 | 11 | — | 弧起点ID |
| ending_node_j | str→string | 0 | 8 | — | 弧终点ID |
| process_lead_time_l_ij | float→int（已验证无小数） | 0 | 5 | 0–23 | 模型期数；XLSB本身未声明日/小时 |
| group_g | str→string | 0 | 7 | — | 产品组类别，无量纲 |

原顺序前5条数据（非表头）：

| starting_node_i | ending_node_j | process_lead_time_l_ij | group_g |
| --- | --- | --- | --- |
| zp7 | zp8 | 0 | car |
| gear-supplier_inv | zp7 | 2 | gear |
| engine-supplier_inv | zp7 | 1 | engine |
| gear-supplier_prod | gear-supplier_inv | 2 | gear |
| engine-supplier_prod | engine-supplier_inv | 1 | engine |

### capacity_at_arc

弧期产能。必需：真实逐期容量。候选主键：`starting_node_i, ending_node_j, period_t`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| starting_node_i | str→string | 0 | 11 | — | 弧起点ID |
| ending_node_j | str→string | 0 | 8 | — | 弧终点ID |
| period_t | float→int（已验证无小数） | 0 | 14 | 61–74 | 离散期索引，不是Excel日期 |
| capacity_c_ijt | float→int（已验证无小数） | 0 | 6 | 0–14700 | 对应弧输出单位/期；按SKU/产品组解释 |

原顺序前5条数据（非表头）：

| starting_node_i | ending_node_j | period_t | capacity_c_ijt |
| --- | --- | --- | --- |
| gear-supplier_inv | zp7 | 61 | 2100 |
| gear-supplier_inv | zp7 | 62 | 2100 |
| gear-supplier_inv | zp7 | 63 | 2100 |
| gear-supplier_inv | zp7 | 64 | 2100 |
| gear-supplier_inv | zp7 | 65 | 2100 |

### max_flow_product_per_arc

SKU流量上限。必需：约束；planned_flow为上限，不是执行量。候选主键：`starting_node_i, ending_node_j, product_p, period_t`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| starting_node_i | str→string | 0 | 2 | — | 弧起点ID |
| ending_node_j | str→string | 0 | 2 | — | 弧终点ID |
| product_p | str→string | 0 | 37 | — | SKU/VIN标识（字符串） |
| period_t | float→int（已验证无小数） | 0 | 10 | 61–70 | 离散期索引，不是Excel日期 |
| planned_flow | float→int（已验证无小数） | 0 | 180 | 1–709 | 对应SKU或组的单位/期流量上限 |

原顺序前5条数据（非表头）：

| starting_node_i | ending_node_j | product_p | period_t | planned_flow |
| --- | --- | --- | --- | --- |
| engine-supplier_prod | engine-supplier_inv | DN4 | 61 | 278 |
| engine-supplier_prod | engine-supplier_inv | DG6 | 61 | 299 |
| engine-supplier_prod | engine-supplier_inv | DK8 | 61 | 260 |
| engine-supplier_prod | engine-supplier_inv | DG8 | 61 | 161 |
| engine-supplier_prod | engine-supplier_inv | D33 | 61 | 168 |

### max_flow_group_per_arc

产品组流量上限。必需：约束；不与弧容量简单相加。候选主键：`starting_node_i, ending_node_j, group_g, period_t`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| starting_node_i | str→string | 0 | 2 | — | 弧起点ID |
| ending_node_j | str→string | 0 | 2 | — | 弧终点ID |
| group_g | str→string | 0 | 2 | — | 产品组类别，无量纲 |
| period_t | float→int（已验证无小数） | 0 | 10 | 61–70 | 离散期索引，不是Excel日期 |
| planned_flow | float→int（已验证无小数） | 0 | 1 | 2000–2000 | 对应SKU或组的单位/期流量上限 |

原顺序前5条数据（非表头）：

| starting_node_i | ending_node_j | group_g | period_t | planned_flow |
| --- | --- | --- | --- | --- |
| engine-supplier_prod | engine-supplier_inv | engine | 61 | 2000 |
| engine-supplier_prod | engine-supplier_inv | engine | 62 | 2000 |
| engine-supplier_prod | engine-supplier_inv | engine | 63 | 2000 |
| engine-supplier_prod | engine-supplier_inv | engine | 64 | 2000 |
| engine-supplier_prod | engine-supplier_inv | engine | 65 | 2000 |

### operations

加工/搬运投入产出规则。必需：与BOM共同编译recipe。候选主键：`node_n, input_product_group_x, output_product_group_y`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| node_n | str→string | 0 | 12 | — | 地点标识 |
| input_product_group_x | str→string | 0 | 7 | — | 投入产品组类别 |
| output_product_group_y | str→string | 0 | 7 | — | 产出产品组类别 |
| input_quantity_in_nxy | float→int（已验证无小数） | 0 | 2 | 1–20 | 每操作投入数量（单位随组） |
| output_quantity_out_nxy | float→int（已验证无小数） | 0 | 1 | 1–1 | 每操作产出数量（单位随组） |
| alpha_nxy | float→int（已验证无小数） | 0 | 1 | 0–0 | 共享操作规则索引/类别；全0，不作为强度 |
| beta_nxy | float→int（已验证无小数） | 0 | 2 | 0–1 | BOM选择/操作规则标记0/1 |

原顺序前5条数据（非表头）：

| node_n | input_product_group_x | output_product_group_y | input_quantity_in_nxy | output_quantity_out_nxy | alpha_nxy | beta_nxy |
| --- | --- | --- | --- | --- | --- | --- |
| zp7 | engine | car | 1 | 1 | 0 | 1 |
| zp7 | gear | car | 1 | 1 | 0 | 1 |
| zp7 | battery | car | 1 | 1 | 0 | 1 |
| zp7 | seat | car | 1 | 1 | 0 | 1 |
| zp8 | car | car | 1 | 1 | 0 | 0 |

### BOM

产品配置与物料依赖。必需：父子关系；处理49条自身关系。候选主键：`mother, child`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| mother | str→string | 0 | 28049 | — | BOM父SKU/VIN ID |
| child | str→string | 0 | 49 | — | BOM子SKU ID |
| individual_input_quantity_q_mc | float→int（已验证无小数） | 0 | 4 | 1–10 | 子件单位/父件单位 |

原顺序前5条数据（非表头）：

| mother | child | individual_input_quantity_q_mc |
| --- | --- | --- |
| 64001 | DK8 | 1 |
| 64002 | D83 | 1 |
| 64003 | DK8 | 1 |
| 64004 | DK8 | 1 |
| 64005 | DQ9 | 1 |

### demands

订单及到期需求。必需：VIN与截止期。候选主键：`node_n, product_p, period_t`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| node_n | str→string | 0 | 1 | — | 地点标识 |
| product_p | str→string | 0 | 28000 | — | SKU/VIN标识（字符串） |
| demand_d_npt | float→int（已验证无小数） | 0 | 1 | 1–1 | 对应SKU订单数量；car为辆 |
| period_t | float→int（已验证无小数） | 0 | 14 | 61–74 | 离散期索引，不是Excel日期 |

原顺序前5条数据（非表头）：

| node_n | product_p | demand_d_npt | period_t |
| --- | --- | --- | --- |
| zp8 | 64001 | 1 | 61 |
| zp8 | 64002 | 1 | 61 |
| zp8 | 64003 | 1 | 61 |
| zp8 | 64004 | 1 | 61 |
| zp8 | 64005 | 1 | 61 |

### initial_inventories

开盘库存及库存界。必需：82行，不能替代91个状态全集。候选主键：`node_n, product_p, period_t`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| node_n | str→string | 0 | 5 | — | 地点标识 |
| product_p | str→string | 0 | 45 | — | SKU/VIN标识（字符串） |
| initial_inventory_I_np0 | float→int（已验证无小数） | 0 | 72 | 3–2480 | 对应SKU单位的开盘库存 |
| safety_stock | float→int（已验证无小数） | 0 | 1 | 0–0 | 对应SKU单位的库存下界 |
| max_inventory | float→int（已验证无小数） | 0 | 1 | 99999–99999 | 对应SKU单位的库存上界（99999为模型给定值，不能称真实仓储容积） |
| period_t | float→int（已验证无小数） | 0 | 1 | 60–60 | 离散期索引，不是Excel日期 |

原顺序前5条数据（非表头）：

| node_n | product_p | initial_inventory_I_np0 | safety_stock | max_inventory | period_t |
| --- | --- | --- | --- | --- | --- |
| zp7 | BEV | 52 | 0 | 99999 | 60 |
| zp7 | D02 | 76 | 0 | 99999 | 60 |
| zp7 | D2I | 73 | 0 | 99999 | 60 |
| zp7 | D33 | 304 | 0 | 99999 | 60 |
| zp7 | D36 | 3 | 0 | 99999 | 60 |

### initial_flows

历史发运/在途。必需：按发运期+提前期恢复到货。候选主键：`starting_node_i, ending_node_j, product_p, period_t`。

| 列名 | 读取类型→建议类型 | 空值数 | 不同值数 | 数值范围 | 单位/含义 |
|---|---|---:|---:|---|---|
| starting_node_i | str→string | 0 | 8 | — | 弧起点ID |
| ending_node_j | str→string | 0 | 6 | — | 弧终点ID |
| product_p | str→string | 0 | 45 | — | SKU/VIN标识（字符串） |
| period_t | float→int（已验证无小数） | 0 | 5 | 39–60 | 离散期索引，不是Excel日期 |
| initial_flow | float→int（已验证无小数） | 0 | 99 | 2–9470 | 对应SKU单位的历史发运数量 |

原顺序前5条数据（非表头）：

| starting_node_i | ending_node_j | product_p | period_t | initial_flow |
| --- | --- | --- | --- | --- |
| battery-supplier_inv | zp7 | BEV | 60 | 200 |
| engine-supplier_inv | zp7 | D02 | 60 | 44 |
| engine-supplier_inv | zp7 | D2I | 60 | 37 |
| engine-supplier_inv | zp7 | D33 | 60 | 150 |
| engine-supplier_inv | zp7 | D36 | 60 | 3 |

## 3. 工作表取舍

为了忠实恢复V3历史模型，12张表都直接或间接必要；并不是每表每列都适合直接进入学习矩阵。

- products、nodes、arcs、operations、BOM：建立物理网络和配方身份。
- demands：配置、到期窗口、被影响订单数等聚合特征。
- capacity_at_arc、两张max_flow表：实际容量与限制。max_flow缺少条目在当前代码里意味着没有该项额外上限，不是0产能。
- initial_inventories、initial_flows、nodes_inflow：分别是开盘库存、历史在途、外部补货资格，语义不能混合。
- 不进入V1数值特征的列：ID、全0运输尺寸、全0alpha、恒定安全库存0与恒定库存上界99999可作为来源/约束审计保留，不用其制造信息量。beta是规则类别而非连续变量。
- 无需从该XLSB提取的不存在工作表：成本、风险情景、Gurobi查询结果、训练标签。它们须关联外部版本化记录，不能从sheet名称推测。

## 4. 清洗与单位规则

保留原列名（含componment拼写）及sheet/Excel行号。字符串ID不转数值。数量只在整数检查通过后转int；不得把表中0当空值。49条mother=child是同品项约定：制造层级去除自环，但同SKU搬运recipe仍保留1:1。

数量单位依SKU而定：车辆、发动机、变速箱、电池包、座椅与电芯不能无权重相加。投入配方系数为“子件/父件”；时间先用period，若后续采用日单位须引用模型协议并明确period_to_day=1的依据。容量×期数只可在同一资产、相同计量口径内求和。原始Excel没有风险强度或价格，不对缺失值填0。


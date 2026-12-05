# BOM 与网络图映射审计

日期：2026-11-23。R=`<REPOSITORY_ROOT>`。本次只设计CSV，不生成CSV或训练集。原始ZIP/XLSB身份、逐表样例见excel_sheet_inventory.md。

## 1. 原始BOM是什么

BOM是三列的加权关系表：`mother, child, individual_input_quantity_q_mc`，不是图片、树形缩进或单独的层级编号。通过父子引用可恢复有向依赖图；多个车辆配置共享零部件，因此整体是共享子件的DAG，不是互不相交的树。

实读87059行，无重复(mother,child)键；包含49条mother=child、系数1的约定行。去除这些自身约定后为87010条真实依赖边：87003条VIN直接配置项，7条非整车制造依赖。最长产品依赖路径为2条边。原始物料主数据28049个ID，构成为：

| 组 | 数量 |
|---|---:|
| car | 28000 |
| engine | 29 |
| gear | 8 |
| battery | 1 |
| seat | 4 |
| seat_componment | 4 |
| battery_componment | 3 |

28000个VIN有104种不含截止期的直接BOM配置。按交付节点、due、weight和完整BOM聚合后有1286个cohort（`src/prefab_v25/data.py:aggregate`、`source.py:compile_network`），不是1286个独立物理网络或1286种独立配方配置。聚合后模型1335个产品标识=1286个车组+49个非整车SKU。

非整车真实配方全部为：

| 父件 | 子件 | 子件/父件系数 |
|---|---|---:|
| Q2J | componment_seat1 | 1 |
| Q4H | componment_seat2 | 1 |
| Q4P | componment_seat3 | 1 |
| Q1A | componment_seat4 | 1 |
| BEV | componment_battery1 | 10 |
| BEV | componment_battery2 | 6 |
| BEV | componment_battery3 | 4 |

BOM的mother=child原始行不进入制造DAG。运输/搬运的同SKU输入输出由operations的1:1规则恢复：起点(node_i,SKU)被扣、终点(node_j,SKU)在lead后入库，它不是同一个节点的自耗回路。电池operations中的input_quantity=20与BOM的10/6/4共同描述同一投入结构，不能在10+6+4之外再扣20。

## 2. 工序、物理连接与交付

物理网络12地点、11弧，无独立production_lead和transport_lead两列；提前期统一来自arcs.process_lead_time_l_ij，并按工序类别解释。节点角色由源码约定和operations匹配，不能把字符串后缀当测量数据。

| 起点 | 终点 | lead（期） | 输出组 | 资源类别 |
|---|---|---:|---|---|
| zp7 | zp8 | 0 | car | 生产/装配 |
| gear-supplier_inv | zp7 | 2 | gear | 运输/搬运 |
| engine-supplier_inv | zp7 | 1 | engine | 运输/搬运 |
| gear-supplier_prod | gear-supplier_inv | 2 | gear | 生产/装配 |
| engine-supplier_prod | engine-supplier_inv | 1 | engine | 生产/装配 |
| battery-supplier_inv | zp7 | 1 | battery | 运输/搬运 |
| seat-supplier_inv | zp7 | 0 | seat | 运输/搬运 |
| battery-supplier_prod | battery-supplier_inv | 1 | battery | 生产/装配 |
| seat-supplier_prod | seat-supplier_inv | 0 | seat | 生产/装配 |
| seat-supplier_trans | seat-supplier_prod | 23 | seat_componment | 运输/搬运 |
| battery-supplier_trans | battery-supplier_prod | 20 | battery_componment | 运输/搬运 |

关键路径：电芯上游运输20期，Pack生产1期，Pack运输1期；座椅部件运输23期、座椅生产0期、座椅配送0期。engine/gear的生产资源虽是同SKU1:1，仍受原生产弧容量约束，不可删除。

订单表demands在zp8指定28000个VIN，各数量1，due=61–74。BOM父VIN与demands.product_p一一关联。必须保留VIN→configuration→cohort及due映射；仅按同BOM合并而丢due，会损坏截止期特征。所有同名group ID仍应加模型版本；推荐用(交付节点,due,weight,排序后的BOM)内容摘要关联，而不是依赖G0000等生成顺序。

## 3. 配方编译与静态复算结果

`src/prefab_v3/base.py:operation_recipes/source_base`把operations、arcs、products、BOM和cohort联合编译成Arc.recipes。beta=1选择匹配投入组的BOM项；beta=0按组投入规则；alpha描述共享操作。原数据alpha全0，当前跨组制造输出量全1。仍应保留原规则，不能把通用规则简化后外推到其他数据。

只执行纯数据编译、排除Gurobi导入和模型构造后，静态结果为1377个(arc,output)配方、3979个投入项。完整Network.state_keys()为1421：1286整车交付状态、44外生源状态、91内部非整车状态。82条原始库存行不是91个状态的全集；另外9个状态的0库存是当前编译器的默认规则，应保存来源标记，不能声称原Excel记录了0。

## 4. 三种标准CSV的设计

下列行数是按已核验V3输入转换时的预期验收值，不是已生成文件。全部表携带model_instance_id、source_xlsb_sha256、source_sheet、source_row或来源映射；ID字段是关联键。

### network_nodes.csv

粒度：一个物理地点，预期12行。主键(model_instance_id,node_id)。

| 字段 | 类型 | 含义 |
|---|---|---|
| model_instance_id、node_id | string | 模型身份和原nodes.node_n |
| node_role | category | production / inventory / source_transport / assembly / delivery；由operations和弧规则核验 |
| in_degree、out_degree | int | 原11弧拓扑度数，不能从Gurobi解构造 |
| input_groups_json、output_groups_json | JSON string arrays | 节点可处理的类别集合 |
| eligible_inflow_skus_json | JSON string array | nodes_inflow资格 |
| state_count_by_group_json | JSON object | 按组计数，不把不同SKU库存加总为数量 |
| source_ref、mapping_version | string | 角色等派生字段依据 |

地点图不足以表达库存与BOM。以后另设state映射(physical_node_id,sku_id,state_role)；12地点、91内部状态、1421总状态不能混为同一种node_count。地点表不存凭空推测的经纬度、距离或供应商评分。

### network_edges.csv

采用长表，一条物理弧×一时期，V3预期11×14=154行、11个不同edge_id。主键(model_instance_id,edge_id,period_t)。

| 字段 | 类型/单位 | 含义 |
|---|---|---|
| edge_id、origin_id、destination_id | string | ID及物理端点 |
| edge_type、output_group | category | production / transport / assembly及输出组 |
| period_t、lead_periods | int/期 | 发运/加工开始时刻及到账时差 |
| nominal_capacity | int/该弧输出单位每期 | capacity_at_arc原值，保留真实0期 |
| group_flow_cap | nullable int | max_flow_group额外上限，无行时NULL+has_group_cap=false |
| product_flow_caps_json | JSON records | SKU上限及来源行号；正式转换可另建规范子表，不能平均成一个弧上限 |
| quantity_unit、capacity_basis | string/category | 如car-unit/period；RAW_XLSB，不与stationary均值混合 |

如果下游图框架需11条静态边，可按edge_id分组形成容量日历向量；同时保存154行长表用于复算。不能用平均容量替换14期原日历。

### bom_recipes.csv

采用编译配方投入项长表，V3 cohort版本预期3979行，1377个recipe_id。主键(model_instance_id,recipe_id,input_sku_id)。

| 字段 | 类型 | 含义 |
|---|---|---|
| recipe_id、edge_id、output_sku_id、input_sku_id | string | 工序/物料身份；输出可能是cohort，须能回到原VIN配置 |
| consume_node_id、produce_node_id | string | 投入在弧起点消耗、产出在终点入账 |
| input_coef_num、input_coef_den | int | 每单位产出的精确子件投入系数，保留有理数 |
| output_quantity | int | 归一化为1单位产出，不能再重复乘原operations投入量 |
| recipe_kind | category | manufacturing / assembly / same_sku_transfer |
| original_mother_ids_ref、operation_rows_ref | references | 原BOM/operations行映射；聚合输出引用多VIN |
| alpha、beta、normalization_rule | category/string | 规则及转换依据 |

原87059行BOM必须保留为来源层及行映射，不能被3979行模型配方无痕覆盖。原始版本和cohort版本必须显式区分。逐配方重算系数，验证电池10/6/4、四种座椅1:1、运输same-SKU和所有装配BOM。

## 5. 图特征路线

Ridge/GB首版用可解释的数值聚合：受扰资产类型、受扰弧度数、到装配最短/最长lead、受扰可达配置/截止期分布、逐资源容量损失率、政策位置库存。可达性只代表结构暴露，不是实际损失或充分可行性证明。

未来GNN应采用(node,SKU)状态—operation—output的异构图/工序超边，或将操作实体显式建点。每个投入同时满足的AND关系不能用“任一子件可达”替代。12地点图可提供物流骨架，BOM图提供消耗逻辑，需求节点提供配置/截止期；通过版本化映射连接。任何路径到期特征必须按V3的61–74窗口重算，不借用V3.3的97期尾窗。

结论：BOM和网络可结构化为三张规范表加关联映射；图图片像素不进入本任务输入。V3口径通过后可进入独立目录中的转换实现，不能直接生成跨版本混合图。


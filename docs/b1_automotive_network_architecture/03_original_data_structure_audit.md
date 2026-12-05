# 原始汽车数据结构审查

直接读取12张XLSB，不使用Scenario Agent、V3.3或B0删减后的正常库存。文件位于仓库上一级`2020_dataset_OfAutomotiveProductionNetwork.xlsb`，SHA256为`1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e`。公开来源：[Mendeley V1数据](https://doi.org/10.17632/pr3sdy5vp3.1)。读取器为`src/prefab_v25/source.py::load_tables`，数量统计辅助编译为`compile_network`，不把其模型约束当成B1约束。

| Sheet | 数据行 | B1用途与限制 |
|---|---:|---|
| products | 28,049 | 28,000 VIN+49非VIN；物料组7；全部运输size=0，不能推导体积载重 |
| nodes | 12 | 工艺/库存/上游状态地点，不等于12家企业 |
| nodes_inflow | 44 | 外部流入资格，不是44项有测量数量的供给 |
| arcs | 11 | 各分支单路径汇聚，无观察到的替代供应路线 |
| capacity_at_arc | 154 | 11×14弧时期；产出流单位/日，非默认吨位 |
| max_flow_product_per_arc | 365 | engine285、gear80；planned_flow语义待与原文式17核对 |
| max_flow_group_per_arc | 20 | 组流量限制/计划；同上，不私自改成必须完成量 |
| operations | 15 | 组工艺资格、投入产出及alpha/beta；非机器排程 |
| BOM | 87,059 | 49自身约定+87,010结构边；不得混淆原始行与编译工艺 |
| demands | 28,000 | 每VIN一辆、节点、到期日；无订单释放时间 |
| initial_inventories | 82 | raw60边界正常库存、物料上下界；非准备窗口起点库存 |
| initial_flows | 117 | 历史启运；按弧提前期恢复到达，不是新的保护资源 |

## BOM审查结果

7组分别为car28000、engine29、gear8、battery1、seat4、seat_componment4、battery_componment3。拼写沿用原ID。最大深度2条边（3层），并非深度任意大的实证BOM。母→子方向，叶44、非VIN母件5、VIN28000。04逐物料给出深度、入出度、展开叶需求及订单覆盖。

真正的非VIN装配边仅7：BEV消耗三类电池组件10/6/4；四类座椅各消耗一个专属座椅组件。发动机、变速器加工流为同SKU的1:1工艺，其内部组件BOM没有记录。49条自身q=1约定逐行保留在`bom_identity_conventions.csv`，只从结构DAG剔除，不将其当作可无投入造物的工艺。

49种非VIN均服务多个VIN，但**底层输入跨多个不同非VIN总成转换的共享数量=0**。整车有104种直接BOM配置，跨配置有共同零部件；这证明订单间配套/分配，不证明共同Cell可以生产多种专用Pack。06、`assembly_product_overlap.csv`及`VIN_configuration_overlap_distribution.csv`分别报告两种共享层级，避免把同一SKU服务很多订单说成多总成通用性。

## 时间、正常资源及实例差异

raw60为边界、61–74为14日履约窗口。原文§4.4给出period=day的依据；只在B1新规格记录该证据，不回写历史B0的未知时间口径。电池三段分别为上游组件运输20日、T1加工1日、T1到OEM运输1日；不是同一企业的采购/加工/运输三个任意参数。来源状态为battery-supplier_trans→battery-supplier_prod→battery-supplier_inv→zp7。

原始正常电池组件930/558/372=93套、OEM Pack52。历史流包含第61日OEM到货200、T1到货159，以及第66/73/80日到达的组件947/422/424套。14日外到达不能用于期内履约。新上游发运的20日提前期也不能被截短。完整记录保留，不采用B0 RSP-C默认排除。其他分支同一规则，无免费删除库存或重复接收历史流。

原文叙述engine28而实际表29；Table7电池示意能力70/490而本XLSB为294/2058。实例值优先实际文件；文本例值不能拼入这个SHA对应实例。公共数据为案例启发生成数据，非全部直接观测。预算、采购/加工/持有货币成本、专用准备资源、真实准备窗口、订单release及真实验收延迟未提供。NULL不能自动补0；若采用零额外验收延迟，只能作为明确的合格到达约定。

## 聚合与编码

按完整BOM、到期日、节点和共同release假设得到1286类订单；源编译1377配方、3979投入项。额外共享完成车配置状态可将配方减到195，但必须先验证全部VIN特异约束与释放属性；104不是订单数量。配置层有314条直接投入边，加7条非VIN装配边为321条池化结构边；42种直接整车零部件中36种跨至少两个不同配置共享，平均每配置3.0192种直接零部件。其余6种仅在一个配置出现，仍可覆盖该配置的多个VIN，所以“跨订单共享”和“跨配置共享”不能混淆。见`configuration_material_coverage.csv`及`configuration_sharing_summary.json`。

合法活动触及135个非VIN节点—物料状态，配置池化合计239；详见`static_verification.json`。不能用资格表的空闲状态或旧版本候选状态数虚增/替代模型规模。

可重现命令：`python scripts/audit_b1_original_data.py`（已有输出时拒绝覆盖）；`python scripts/verify_b1_architecture.py`（同样拒绝覆盖既有验证）。均不导入求解器。所有数量层次在`data_audit.json`分别保存。

# 原汽车案例参数冲突与版本口径

本轮重新读取源XLSB全部12表，SHA=1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e。28,000辆VIN、49非VIN、12节点11弧、87,059条原BOM、82库存、117历史流、154弧时期能力与原表一致。逐原始行证据在evidence/parameter/raw_row_lineage.csv.gz；表名/物理行/列名和整行SHA可恢复每项数组元素。BEV按demands连接BOM中child=BEV严格筛出3,003辆；按节点/到期/完整BOM得到28组。订单释放缺失，28只是条件性聚合，不能把due当release。原多产品完整案例与电池子集分开维护，3003不是全部需求。

本轮重新读取artifacts/v3_phase30_20261111_104032/replication_target_comparison.csv作为历史复现证据，不重新运行模型。原Scenario A总未满足BEV1552匹配，但这不证明所有时间/系数/目标结构一致。Scenario B的客户交付偏离due=0与提前装配/期末未用装配能力不是同一指标。

原文Table7上游t67容量490，XLSB同类记录2058；其他电池加工/运输示意70与原表294比例也为4.2。这是所指字段的版本差异，绝非所有需求、库存、成本、能力统一除4.2的依据。原文Eq17 D60 t65承诺equal40，而公开字段为planned_flow=22，既有公开实例按upper22处理。不能同时强行套等式40和上界22。

建议独立保留PUBLIC_XLSB_SHA1ea0...为正式结构与公开数值参照，PAPER_ILLUSTRATION_70_490_EQ17_EQUAL40只作纸面例值版本；未取得全部一致原始数据前不混合。B1候选正常计划需分别声明UPPER或FIXED，数值不改，FIXED反事实版本须独立身份及可行性审查。本轮不改旧V3复现、不以V3标签冒充B1。公开案例含模拟/随机生成成分，不称完整企业观测。

# 原始案例、论文图示与BTO研究版本的边界

本轮用pyxlsb独立读取全部12表，原件SHA256为 `1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e`。逐单元格数值见 `evidence/source_numeric_values.csv.gz`；字段范围、最小/最大值、样例见 `evidence/source_field_checks.json`。

|事实|原件定位|复核|
|---|---|---|
|28,000整车订单|demands第2–28001行，数量C列 `demand_d_npt`，按表头定位|28,000条；不能把VIN编号视为连续物理数值|
|3,003 BEV订单|demands.product_p关联BOM mother=VIN，child=BEV，系数1|3,003，不从风险结果反推|
|28组BEV条件聚合|节点、截止期、完整VIN BOM组合|28；缺订单释放，不能证明BTO精确聚合|
|10/6/4完整套组|BOM mother=BEV的三个非自身子项|精确恢复；自身BEV=1是原始约定，不循环消耗|
|12节点、11弧|nodes、arcs|原件；无虚构替代路径|
|Pack加工/运输能力294|capacity_at_arc!D100:D113及D30:D43，结合起终点和时期定位|对应论文示意70，比例294/70=4.2|
|供应商组件运输放行2058|capacity_at_arc!D134、D141，时期67和74|对应论文490，2058/490=4.2|
|Eq17例子|原论文重构Eq17，与max_flow_product_per_arc!E163，D60，t65|原件22，对照论文40；不能因4.2对所有表统一缩放|
|正常计划|两个max_flow_*表的planned_flow字段|原确定性上界与BTO FIXED等式必须独立解释；无正常PRE已承诺占用表|

第一行的数量字段为demands!C，交期为D；保留表头为权威，避免将列字母误写成单位。Eq17冲突来源同时追溯 `docs/b1_automotive_network_architecture/02_source_paper_model_reconstruction.md`、`docs/b1_r_integrated_research_audit/parameter_source_coverage_report.md` 及本轮原始E163。论文全文本轮仍未取得，70/490/40的论文端定位沿用有身份记录的重构，不能升级为本轮原PDF重读。

四个独立身份：RAW_XLSB_V1=不缩放公开工作簿；PAPER_ILLUSTRATION=论文图/例值（不与工作簿自动一致）；BTO_CASE_CANDIDATE=还须释放、资格、共有库容、费用、准备资源和风险赋值；SYNTHETIC_M3_HAND_V2=本轮有限枚举。四者不相互覆盖或冒充。原件没有采购、增量加工、运输货币费用；transportation_size全零也不证明仓库中物料没有体积。来源性质暂无法确认的公开案例字段标UNKNOWN，而不冒称企业OBSERVED_DATA。

过去总交付26,448/缺口1,552的复现记录只作已存历史资料（`artifacts/v3_phase30_20261111_104032/`），不是本轮新解，也不是BTO风险后校准。未运行复现求解。

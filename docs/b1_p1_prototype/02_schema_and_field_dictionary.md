# 实例schema与字段解释

权威可执行schema是`src/prefab_b1_p1/schema.py::validate_instance`；机器可读字段清单为`instance_schema_fields.csv`。输入为精确JSON：整数或有理数字符串，拒绝浮点、NULL数值、未知启用字段、重复身份、无穷活动界和不完整风险轨迹。以元数据源类别、字段单位表和活动资格表共同解释参数；案例缺失数据不经此接口自动填值。

根字段包括版本、身份、证据范围、W/H、预算、BTO模式、全局计划模式、费用账规则、固定资格来源，以及nodes/states/activities/resources/orders/history/plans/scenarios。

`zero_event_order`必须显式给出PRE/POST全部零日活动的拓扑顺序，不能缺失或由真实案例编译器猜测。它定义每日重复的有限子事件域；日内任意拆批重排不属于本原型的等价性声明。

- `states`是固定资格批次状态，不一定与物理SKU一一对应。node/material决定物理分组；各标签必须有一致的体积、单位与物理库存上界。`initial`仅为已合格正常自由库存；`locked`仅控制新增保护量的累计释放，不能用它伪装正常锁定批次。`bound`必须不小于正常量、全部历史量及各有界活动总产出的安全总供给界，避免随意裁剪可行域。
- 活动输入输出均是状态→每批整数数量。一份批次变量同时消耗全部投入并获得全部联产品。`max_batch`是每个合法启动时点的有限上界；成本是每批增量支出，管道费为每批·日机会费。PURCHASE无投入、有有限量界；TRANSPORT不改变SKU/单位，起讫物理节点不同；ASSEMBLY只为指定订单产出一辆成车。
- `resources`给专用准备日能力、整个窗口总配额、追索总能力与已知其它历史占用。活动占用核offset按启动后日偏移计。S资源只能作用于采购完成日；D资源只能作用于运输启动日；P资源可使用预先定义的持续占用核。全部占用尾部能力及其它历史占用必须显式提供。历史批次自身持续占用由其dispatch/arrival和occupation系数派生，不再重复放进其它历史占用。
- `history`每行一个唯一尚在途批次，dispatch<=0、arrival>0、固定数量，`in_initial=false`。假如原数据记录已在0前成熟，应在源编译层留档并由正常盘点接续，不再次注入。期外到达保留管道身份。
- `orders`拥有唯一成车状态、整数需求、释放/截止期、整数权重；一个类可以包含多个严格同质订单。真实数据聚合前，release、身份限制、完整BOM等所有条件必须一致；原数据没有release，故源编译只给条件性聚合。
- `scenarios`对每个追索资源支持日给完整能力，对每个历史批次给非负延迟，对每个锁定状态给0..H累计比例。原型不随机改变BOM、订单或物理资格。资源总能力减去已知持续占用，不能把已扣占用的净能力再减一遍。

证据类别：RAW_CASE、DERIVED、PHYSICAL_BOUND、LITERATURE_PROXY、DESIGN_FACTOR、UNKNOWN。数值求解实例中所有启用必需参数禁止UNKNOWN；静态汽车编译对象另标`SOURCE_STRUCTURE_ONLY_NOT_SOLVABLE_INSTANCE`，允许缺口NULL而不能传作完整Instance。小实例全部DESIGN_FACTOR，不是企业真实参数。

结构不完整或不一致的输入被拒绝；结构完整但硬约束互相冲突的输入允许进入模型，并明确返回INFEASIBLE，而不是在schema中擅自放宽约束。一般正常锁定批次、MTS、最低批量二元启动及跨揭示保护作业未启用，未知字段直接拒绝。

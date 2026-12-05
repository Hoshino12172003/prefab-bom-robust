# 服务口径

nominal_total_demand=3003 BEV，raw VIN=28000；risk_exposed_demand=3003（模型潜在暴露订单，非实际事件归因）；eligible_service_demand=3003（全部28组进入风险后服务目标）。certified_normal_service：各固定政策NR见matched_counterfactual_results.csv；真实企业正常服务UNKNOWN。

风险揭示tau=60，风险后61..74，28组due全部位于窗口；模型不计风险前订单完成，原始数据也未提供实际完成日期，不能推断企业已提前完成0辆。订单释放时间NULL，demands只有node_n/product_p/demand_d_npt/period_t，Order映射due，不将其当作release。Cell/T1/OEM电池路径必要截止期可达订单上界分别{'Cell': 2658, 'T1': 2951, 'OEM': 3003}，这些不是考虑所有非电池资源后的精确可交付量。

20为准备入料路径，1为加工，1为T1-OEM运输；准备窗20/21/22是研究临界点，period_days=NULL。原915为文件保护清单条目，不是915条独立风险观察；U0只有55条不同轨迹。

RSP-C_ZERO移除了普通电池信用而保留非电池正常库存/历史流，不能用172/3003或215/3003作为企业实际服务率。0是No-buffer风险准备基线；104是Cell-only及W20；148为C_pre108混合；172为Full/T1中心ALL55；215来自NR下Cell215政策，风险目录、资源与状态不同，不能混为同一实验。所有真实经济/运营校准保持BLOCK。

# T3独立Q契约
stage=T3，独立8任务/8次，与Gate2额度不互通。采用冻结build_exact_q，逐个固定全部PRE q/J/X及源实例/政策身份，只最大化指定情景合法服务。使用冻结evaluate_with_session，OPTIMAL、gap0、精确整数原行与完整政策固定、objective/bound及独立预期一致才给EXACT_Q_CERTIFIED；普通max-min返回S仍标NOT_EXACT_Q。
8个冻结单元模型哈希和政策字节不改；原协议213次没有同一完整PRE固定、单情景服务目标证书，初始可复用精确Q数0。T3只有在全部35例通过且Gate2结果由独立审阅者验收后签发独立授权。本轮不实现后悔模型或完全信息最优政策新目标。

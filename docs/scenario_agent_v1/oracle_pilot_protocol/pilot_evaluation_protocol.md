# Pilot评价协议（冻结，未授权执行）

Pilot只诊断配置敏感性，不以Agent获胜、风险激活或出现翻转为成功条件。完整证书覆盖率是运行质量指标，不能据Q删掉风险或policy。原始policy与7RHS全矩阵保留；NR作为参考，6个风险构成推荐目录。由于风险限制只会削减资源，精确NR应不低于任何风险Q；违反时停止兼容性审查，不修补标签。Regret对全部7RHS取min与六风险min相同；若单调性核验失败，不进行该等价替换。

1. Activation：对每个risk family、severity、budget、support报告Loss=同policy NR-Q的零/正/负值及缺失数，激活率分母只含有效NR配对。报告分布、范围、max和每个原始值；28000-Q仅为服务缺口。
2. Rank：按同一六风险全目录及同severity三族子目录分别评估；policy pair严格逆序定义为Q差乘积<0，tie-to-strict/strict-to-tie单列。两侧均严格的场景对作为逆序率分母，分母0则NA；tau-b未定义为NA。保留全部真实worst ties，不按名称拆分。报告worst-set diversity、change、disjoint switch、Jaccard、族切换；主要worst margin取排序后前两个Q之差（最坏并列时为0），另报next-distinct margin为首个更大Q与最小Q之差（全同分时NA），避免混淆。逐条报告实际差，不以“显著”替代数值，不设置事后有利阈值。
3. 固定K与成本比较七种support；资本整数取整造成spend差异必须同时报告，不能等同于严格等投入因果实验。固定policy比较两个severity（同onset64/duration7）；同百分比不代表三个物理资源同损失。同配置跨两个K单列。配对重用政策，不视为独立统计试验。
4. Catalog：frozen_catalog_baseline.csv在求解前固定每个policy的推荐场景与历史分数。只用现有Phase32P、同target instance的去重(policy,RHS)Q，排除当前目标policy全部历史标签；同RHS历史均值升序，缺失RHS仅用其他政策的六风险历史总均值作为预测fallback，绝不补造Q标签。并列预测按RHS hash稳定排序；真实并列不拆。不得将本轮pilot结果用于重算该baseline。
5. Regret(x)=Q(x,推荐场景)-min_s Q(x,s)，vehicle单位；记录推荐是否属于真实最坏tie set、命中频率、regret分布/max，按policy、K/support报告。它评估静态排序错误的服务目标差，不证明实际Oracle调用数或C&CG墙钟收益。不得仅按翻转次数判定有求解价值。
6. 超时/缺失/不精确格保留状态。只有同policy六风险及NR全部认证后，才计算完整目录指标；两个policy均有相同完整目录才配对。不得通过删困难格生成完整组。局部可认证子目录只能单独描述，不作为全目录评估。没有ML拟合或模型选择。

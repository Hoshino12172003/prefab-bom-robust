# M0–M3统一物理域候选规格
仅数学设计；未开发后悔优化器。$\mathcal X^P$为冻结准备形成域，$\mathcal X_\omega=\{\xi\in\mathcal X^P:Y(\xi,\omega)\ne\varnothing\}$，部署政策域$\mathcal X_\Omega=\cap_\omega\mathcal X_\omega$。不可行Q未定义，不写零；共同域为空则鲁棒不可行。

$$Q(\xi,\omega)=\max_{y\in Y(\xi,\omega)}S(y),\qquad V(\xi)=\min_\omega Q(\xi,\omega). \tag{BR.01}$$

不完全追索下必须区分两种先见基准：
$$c^R_\omega=\max_{\xi\in\mathcal X_\Omega}Q(\xi,\omega),\quad c^H_\omega=\max_{\xi\in\mathcal X_\omega}Q(\xi,\omega). \tag{BR.02}$$
两者物理资源/预算/正常条件相同，区别仅在已知单情景时是否仍须对其它未发生风险保持硬可行性。建议主比较采用共同鲁棒域$c^R$，自然完全信息$c^H$作标记清楚的敏感性；相对完全追索时相同。用户“完全知道情景”的自然解释可能为$c^H$，论文必须公开所选约定，不可混用。下文c固定且对部署政策$c_\omega\ge Q$。

$$R(\xi)=\max_\omega[c_\omega-Q(\xi,\omega)],\quad D-Q=(D-c_\omega)+(c_\omega-Q). \tag{BR.03}$$
非单位服务权重用$D=\sum_o w_od_o$，不能车辆数减加权服务。分解是KNOWN_RESULT；第二项是先见机会损失，非现实必能全部消除。

M0为$\operatorname{lexmax}_{\mathcal X_\Omega}(V,-C)$，得$(V^*,C^*)$。M1同目标加BF固定用途。M2在同域最小R；如需成本次级必须预注册，不能按喜欢的代表解事后添加。M3：
$$\min R(\xi)\quad\mathrm{s.t.}\quad V(\xi)\ge V^*-\delta,\ C(\xi)\le C^*+\epsilon,\ \xi\in\mathcal X_\Omega. \tag{BR.04}$$
原预算B仍保留，epsilon不得突破B；delta/epsilon非负，为服务量/费用单位的偏好参数，不是企业观测。

有限情景展开可用共享xi、逐情景合法y，加$S(y_\omega)\ge V^*-\delta$、$r\ge c_\omega-S(y_\omega)$并min r。PROVED：有限有界且最优可达时，若真实Q可行可逐场景选达到Q的追索；反向有Q>=S，真实R<=r，故最优值相等。但非绑定返回S仍不一定等于Q，排序必须另用固定完整政策的精确评价。

关键边界：delta=epsilon=0的M3可行政策恰是M0词典序最优面。因此任何不恶化服务/费用的后悔改善必为最优面筛选，不能声称创造了新的服务—成本前沿；若最优面唯一或其所有Q向量相同，M3没有增量。完全信息c尚需独立认证，现有8个固定政策Q不能替代。

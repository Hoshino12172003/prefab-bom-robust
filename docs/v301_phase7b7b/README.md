# Phase 7B-7B | 联合履约割原创性与适用边界

基线 33cb4e8baa5488b8a2447e9391693c03d122bcfa。定向审查，2026-12-19。结论 CONDITIONAL PASS，NOVELTY_UNKNOWN。只新增证明与穷举，未改变 6G、6H、7A 或执行授权。

## 文献证据

检索词包括 “minimum number of tardy jobs” “total tardiness”、equal-length bicriterion scheduling、lot sizing service levels backorders valid inequalities、inventory rationing threshold clearing、robust production routing backordering decomposition、Lagrangian cuts stochastic integer programming。按目标、分配、约束投影和分解比较。下列为实际读取范围，非系统综述。

|近邻与原文|核验位置|对本文的限制|
|---|---|---|
|[Vairaktarakis & Lee, IIE Transactions 1995](https://doi.org/10.1080/07408179508936738)|摘要，正文未取得|固定最少迟交任务数再最小化总延期已有先例。全部完工且等权时前两级同序，本文还允许观察窗末未交、共享PRE和不同最坏轨。不能主张目标首创。|
|[Zhang et al., JCO 2025](https://doi.org/10.1007/s10878-025-01353-9) · [摘要](https://ideas.repec.org/a/spr/jcomop/v50y2025i3d10.1007_s10878-025-01353-9.html)|摘要及书目信息，正文未取得|等长任务、均匀并行机、迟交数量和总延期。将可用完工槽累计为 A 是关键交集。须核对是否含等价的前后缀闭式、任意门槛算法。不能断言没有。|
|[Gade & Küçükyavuz, Formulations for Dynamic Lot Sizing with Service Levels](https://optimization-online.org/wp-content/uploads/2010/12/2844.pdf)|公开稿(49)–(58)，尤其(52)(57)(58)|期末积压是跨过时点的延期分配量，服务约束限制迟供需求总量。原式末期清空且限制库存积压共存。本文允许两者并存，不能直接搬用互斥条件。下文证明两锚行是类似分配松弛的投影。|
|[Tomazella et al., IJPR 2023](https://www.research.ed.ac.uk/files/344945518/TomazellaEtAlIJPR2023ServiceLevelDriven.pdf)|作者稿 §3.1 (1)–(3)、(5)–(7)、(16)|区分当期未按时满足量与存量积压，包含采购生产与预算。本文将原始量纲的两个指标同时投影至缺轨主问题，不主张首次区分流量和存量。|
|[Deshpande, Cohen & Donohue, Management Science](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Threshold-rationing---MS.pdf)|threshold clearing 段|保留库存和回补积压的权衡已有先例，需求等级阈值不同于截止日门槛。|
|[Zouadi et al., Annals of Operations Research 2024](https://pure.qub.ac.uk/files/608897290/s10479-024-06190-3_1_.pdf)|出版稿(16)–(23)、(25)–(44)|按时、欠交、取消与服务约束，价格风险，路由和客户订单安排在先，生产在后。不能主张首个包含欠交的鲁棒分解。|
|[Deng & Xie, On the ReLU Lagrangian Cuts](https://optimization-online.org/wp-content/uploads/2024/11/ReLU_Lagrangian_Cut.pdf)|预印本传统线性割(4)|将状态写成 (x,z)，斜率取 (−γ,m)，值函数换为下界 J，就得到 7A 的截距最小化。这里未使用 ReLU。|

## 公式级判定

固定同一情景、同一订单集合。令 E_t 为截至 t 到期且最终错过各自截止日的单位数，C_t 为截至 t 已迟交补回数，U_t=E_t−C_t。末期仍未交也算错过。令 K=Q−z。随日期 E,C 非减，E_last≤K。累计交付上界 A_t 给出 U_t≥h_t=D_t−A_t，且 U_t≥0。即使提前交付也成立。

对 s≤t≤a，E_t≥E_s≥h_s，C_t≤C_a=E_a−U_a≤K−h_a。相减即 U_t≥h_s+h_a−K。取前后缀极值得 7A。**这是本文从分配松弛独立推导的关系，不是声称 Gade 原文列出了此割。** 只要 A 对连续流仍有效，推导对分数分配也成立。故不能笼统声称分离了完整分配 LP 的分数点。整数取整的 A 需另证。少情景主问题缺少对应分配块，投影仍可能排除伪可行点。

库存行同理。给定合法下界 J(x,z)，取斜率 π=(−γ,m)，截距 inf[J(u,v)−π·(u,v)]。代入实际点即得 b≥π·(x,z)+截距。与传统线性拉格朗日支撑形式相同，替换为松弛 J 可能更弱。6G 的具体价值在于利用 BOM 时滞和库存信用构造低成本截距。6G bounds.py 仅枚举 U14 松弛状态并固定单锚，6H 没有实测 7A 多锚或下述多峰行。

## 新边界与多峰累计不等式

单轨最优 z 不一定等于全局锁定 z。五日三订单截止 (0,2,4)，可用套组增量 (0,1,0,1,0)，均日0释放。锁 z≥1，K=2。日末缺口 (1,0,1,0,1)。逐日联合界仅为 3。要达到 3 必须日1和日3分别清掉此前欠车，导致三单全部迟交。可行交付 (1,5,3) 取得 BD=4，5 表示末期未交。若锁 z=2，界和最优值均为5。原定理只保证该池自身的最大 z 下精确，未被推翻。

任选有序日期 p0<t1<p1<...<tr<pr。记 L=max(0,h)。因 C 非减，

    E_pi − E_ti ≥ U_pi − U_ti ≥ L_pi − U_ti.

利用 E 非减将这些互不重叠的增量与 E_p0 相加，至多 K。因此

    Σ_i U_ti ≥ Σ_{j=0..r} L_pj − K
    b ≥ Σ_{t 不在所选谷日} L_t + Σ_j L_pj − K.

峰日仍保留在第一项，它们贡献本日积压，第二项只界定谷日欠量。可与原界取最大，不可任意相加。r=1 给出单谷两锚关系。上述例取峰 0,2,4 和谷 1,3 即 3+3−2=4。两个谷日共享同一迟交额度，旧界单独使用两次额度而低估。式中 L 若依赖 PRE，入模需固定有效仿射分支或另证提升。该行也是单调性消元结果，尚不能称首创、凸包或普遍更强。下一轮重点核查区间覆盖、累计正变差、库存分配投影及相应网络流割的等价性。

## 复核与准入

执行 python -B docs/v301_phase7b7b/audit.py。交付日期独立穷举，按交付日差计算 BD，仅将 7A 函数用于取对照界。四日例 z=2 面积/单锚/联合/精确为 3/3/4/4。五日例 z=1 为 3/3/3/4。另对固定三个截止日、全部32种二元到货和2795个可行到货与交付组合检查三峰式，无违反。未进行 Gurobi 求解。

论文可主张研究了多级供给可达性和共享迟交额度在缺轨主问题中的联合强化，给出可检验的严格性条件。不可主张首创双目标、库存提升通式、首次鲁棒分解或已证明普遍加速。进入 7C 前应分开标记单锚、多锚、多峰三个版本，保留无效面板，匹配 Direct 同割和 C&CG 无割，单独记录生成代价。1995、2025 主文和多峰对应先例仍待核实。算法候选尚未冻结。

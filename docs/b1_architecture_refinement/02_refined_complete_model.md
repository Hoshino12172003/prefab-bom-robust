# B1-R：数学闭合性整改后的完整候选规格

日期2026-12-03。本文件取代原架构07文件的**候选数学表达**供审阅，不覆盖该文件，不改变B0/U0。编号B1R.01–39与B1.01–39逐组对应。这里的闭合是给定合格输入后的数学定义，不是实际数值实例、企业校准或求解器验收。全部变量域和模式均由事前数据冻结，不按风险结果选择。

## A. 集合、物理资格与边界

$\mathcal S$为合法节点—物料资格状态；普通状态是$(n,m)$，BTO成车状态另带订单类标签$o$。映射$n(s),m(s)$返回真实物理节点和SKU，$\mathcal C_{phys}$把同一$(n,m)$的不同标签状态分组；同一物理SKU库存上界必须跨标签求和，不能每个标签各得一份上界。$\mathcal G$为**保护物料批次/资格类**。准备库存索引为$\mathcal L\subseteq\mathcal S\times\mathcal G$；简记$l=(s,g)$，$s(l)$为其资格状态。一个固定输入类只能通过有资格的采购/转换活动进入固定输出类，投入产出矩阵$b^-_{la},b^+_{la}$为数据，不存在无资格的免疫重贴标签活动。不同类可以是同一物理SKU；批次类别不是自由优化拆分变量。

$\mathcal L_B\subseteq\mathcal L$为允许形成终端保护库存的类；$\zeta_l\in\{0,1\}$预先指定该类是否适用锁定释放。默认无风险前整车预装配、无跨揭示未完成保护作业。正常库存$N_s$在揭示时独立给定并已合格，不从准备开始再次借用；对同一物理组$c$的标签分解必须事前固定并满足$\sum_{s\in c}N_s=N_c^{raw}$，不能给每个订单标签复制同一库存。同组的库容系数$v_s$相同。若正常库存中有锁定批次，必须在输入中另列正常固定批次及其释放表；本基准不把正常库存自动套入保护锁定。

资格状态集合必须覆盖全部正的正常盘点、仍在途批次以及合法活动投入/产出；发现正数量无法映射时拒绝实例，不能通过省略状态静默丢掉正常资源。

$A^-$为带准备类资格的活动；$A^+$为追索物理活动。采购为有明确数量界的零投入活动；生产/运输按完整投入产出定义，不以group相同推断替代。跨产出联产用一份批次变量及完整输出向量，不能逐产出重复取得投入。第一阶段$q^-_{ae},J_{le},X_l\in\mathbb Z_+$；第二阶段$q^+_{ae\omega},F_{se\omega},y_{oe\omega}\in\mathbb Z_+$。$F$只含可用库存，锁定量另记$L$；管道按未完成批次另记$P$。

有限日集合$\mathcal D^-=\{-W,\ldots,0\}$、$\mathcal D^+=\{1,\ldots,H\}$，$W\in\mathbb Z_+,H\in\mathbb Z_{>0}$；全部准备日均开放，不增加无依据机会日历。$\tau$位于第0准备资源期结束后、第1追索资源期开始前。$0^+$只有初始边界和瞬时释放，没有新的追索启动；因此同一实际资源日不会在两阶段各获一份全容量。若实际揭示切在同一资源日内部，必须分配该日的剩余资源并把跨界占用加入充分状态，不能套本基准的终端仅库存命题。订单$o$有整数完整车辆需求$D_o$、释放日$r_o$、截止日$d_o$、权重$w_o$，默认$w_o=1$。风险集合必须有限且非空；空事件像集合属于无效输入，不把空min当无风险最优。没有数据的release、费用、资源和库容不能补零，必须明示假设或保持数值实例未就绪。所有资源支持日必须覆盖活动占用尾部；未给定的未来占用能力不能按无穷大处理。

## B. 事件拓扑与活动时间

每个日$t$有事前固定的有序子事件$E_t$。先到货/释放；然后按零提前期依赖DAG逐活动“启动消耗→完成入库”；最后启动正提前期活动并交付。所有子事件可有相同日时钟，持续时间为0，故不增加最低驻留时间。零提前期输入状态到输出状态的依赖必须无环；检测到环则该输入不属于本规格的可编译域，不能任意排序破环。正提前期活动的到货在对应未来日的到货子事件处理。

$$\theta_{\kappa(a,e)}=\theta_e+\ell_a,\quad \kappa(a,e)>e;\quad
\ell_a=0\Rightarrow \operatorname{rank}(\mathrm{consume}(a,e))<\operatorname{rank}(\mathrm{produce}(a,e)).\tag{B1R.01}$$

零日链每个中间状态记录余额，禁止以日净余额替代。新增等待/验收只允许作为明确的合格活动或固定资格延迟；没有依据时保留“合格到达”约定，不声称企业实际验收零时长。

$$\mathcal Q^- =\{(a,e):a\in A^-,\ -W\le\theta_e,\ \theta_{\kappa(a,e)}\le0\},\qquad
\mathcal Q^+ =\{(a,e):a\in A^+,\ 1\le\theta_e\le H\}.\tag{B1R.02}$$

追索允许必要启动在$H$后完成：完成事件在扩展时间轴中定义，期内不入库，计期末管道。否则固定末期计划可能被索引静默删除。若无此义务，删除期外完成活动须先证明不改变可行性/目标，而非默认删去。准备所有活动及其资源占用均在$0^-$前结束；不允许准备作业占用未知的风险后能力。

## C. 风险前形成与费用

$$J_{l,e^-_0}=0.\tag{B1R.03}$$

$$J_{le}=J_{l,e-1}+\sum_{(a,j)\in\mathcal Q^-:\kappa(a,j)=e}b^+_{la}q^-_{aj}
-\sum_{a:(a,e)\in\mathcal Q^-}b^-_{la}q^-_{ae}.\tag{B1R.04}$$

$$J_{le}\ge0,\quad X_l=J_{l,0^-};\qquad X_l=0\quad(l\notin\mathcal L_B).\tag{B1R.05}$$

即使实现只生成许可索引，也必须与该全域零延拓等价。非保护状态可以作为准备过程的中间状态，期末必须为0，不能留下免费残余保护库存。

令$k^-_{ha,j}\ge0$为活动在启动后第$j$日使用资源$h$的量，支持外取0。日容量必须聚合**全部同日子事件**：

$$\sum_{d\in\mathcal D^-}\sum_{e\in E_d^-}\sum_{a:(a,e)\in\mathcal Q^-}
k^-_{ha,t-d}q^-_{ae}\le C^-_{ht}\qquad\forall h,t.\tag{B1R.06}$$

$$\sum_{(a,e)\in\mathcal Q^-}\bar k^-_{ha}q^-_{ae}\le\bar C^-_h.\tag{B1R.07}$$

06与07是可分别声明的逐日能力和窗口总配额，不能重复当成两份资源。正常总能力不自动成为专用准备配额。若没有完整正常准备轨迹，准备库容$U^-,V^-$解释为专用/净配额，不声称已证明对正常业务无挤占。

$$\sum_{l:s(l)=s}J_{le}\le U^-_{se},\qquad
\sum_{l:n(s(l))=n}v_{s(l)}J_{le}\le V^-_{ne}.\tag{B1R.08}$$

$$H_l=\sum_{e\in\mathcal E^-\setminus\{0^-\}}J_{le}(\theta_{e+1}-\theta_e).\tag{B1R.09}$$

$$Z^-_{ae}=q^-_{ae}(\theta_{\kappa(a,e)}-\theta_e),\quad
P^\pm_{a,e}=\sum_{j\le e<\kappa(a,j)}q^\pm_{aj},\quad P^-_{a,0^-}=0.\tag{B1R.10}$$

$H$为物料单位·日，$Z$为批·日；管道不属于节点可用库存。$P^+_{a,H,\omega}$只记录尚未完成的批次，不用于期内履约；历史在途另按唯一批次记录，不能再计入$P^+$的新增启动。

$$C_{\rm prep}=\sum_{(a,e)\in\mathcal Q^-}
(c^u_a+c^p_a+c^f_a)q^-_{ae}+\sum_l h_lH_l+\sum_{(a,e)\in\mathcal Q^-}g_aZ^-_{ae}.\tag{B1R.11}$$

不适用的费用分量为明确结构零；未知费率不能当零。采购本金只计一次，处理/运输是增量，不再叠加终端总成价值。节点持有与管道机会费的计费范围互斥；如$h$已含资金机会费，同一状态不再加另一资金费。

$$C_{\rm prep}\le B.\tag{B1R.12}$$

预算与二级目标同口径。货币数据不全时使用明示归一化/情景参数，不称真实企业预算；真实费用缺失不否定符号模型。

## D. 锁定归属与揭示共同库容

$$X_l^L=\zeta_l X_l,\quad X_l^F=(1-\zeta_l)X_l,\quad
K_{lt}(X_l,\omega)=\lfloor\rho_{lt}(\omega)X_l^L\rfloor.\tag{B1R.13}$$

$\zeta$、批次资格及活动的类映射全部事前固定，不允许为了免疫而重分$X^L/X^F$。同物理状态有不同释放属性时必须分为不同$l$。改变锁定类别只允许有物理依据、明确投入/成本/时间的转换活动。$\rho$为非递减累计合格比例，完整事件映射见07风险规格。

$$R_{le\omega}=K_{l,e,\omega}-K_{l,e-1,\omega}\ge0,\quad
L_{le\omega}=X_l^L-K_{l,e,\omega},\quad 0\le K_{le\omega}\le X_l^L.\tag{B1R.14}$$

仅释放子事件的$K$增加；其余子事件沿用前值。$\rho=p/q$时用整数关系$0\le pX_l^L-qK\le q-1$精确表示floor。已经释放不能再锁回，不能直接拿非单调即时容量系数充当$\rho$。

$$F_{s,0,\omega}=N_s+\sum_{l:s(l)=s}(X_l^F+K_{l0\omega}),\quad
\sum_{s\in c}\left(N_s+\sum_{l:s(l)=s}X_l\right)\le U_{c0}\ (c\in\mathcal C_{phys}),\quad
\sum_{s:n(s)=n}v_s\left(N_s+\sum_{l:s(l)=s}X_l\right)\le V_{n0}.\tag{B1R.15}$$

原来只有文字提及的共同库容现在显式作用于揭示时刻。可用+锁定的总物理量恒为$N+X$，不随$\rho_0$降低。不能因放行较少而少算占库。

## E. 风险后物料、能力和订单

风险后若释放后各批次属性完全相同，可合并自由库存到物理$s$；若后续资格仍不同，必须保留其属性状态，不能合并。$\chi_{so}$只提取已完成、兼容的整车，不再扣一次组件BOM。

$$F_{se\omega}=F_{s,e-1,\omega}+H^N_{se}(\omega)+\sum_{l:s(l)=s}R_{le\omega}
+\sum_{(a,j)\in\mathcal Q^+:\kappa(a,j)=e}b^+_{sa}q^+_{aj\omega}
-\sum_{a:(a,e)\in\mathcal Q^+}b^-_{sa}q^+_{ae\omega}-\sum_o\chi_{so}y_{oe\omega}.\tag{B1R.16}$$

采购属于零投入活动，不能再额外叠加同一份外部供给。$H^N$只包含固定历史到达；尚未到达/完成/合格的量均不能进入$F$。

$$F_{se\omega}\ge0.\tag{B1R.17}$$

$$O^N_{ht}(\omega)+\sum_{d\in\mathcal D^+}\sum_{e\in E_d^+}\sum_{a:(a,e)\in\mathcal Q^+}
k^+_{ha,t-d}q^+_{ae\omega}\le C^+_{ht}(\omega)\qquad\forall h,t.\tag{B1R.18}$$

资源含新供给到货配额、生产及运输启动能力；相应$k$分别在采购到货日或活动启动日取非零。$O^N$是揭示前已启动正常作业的固定跨期占用，不是新的调度决策；原始吞吐型资源仅启动日消耗，故已启动历史在追索日的该项为结构零。若资源连续占用跨期，则需计入已知$O^N$、定义全部资源尾部，或明确输入容量已扣同一占用并令此项不再重复扣；缺失不能静默当零。全部同日子事件共用同一日总能力，不给每个子事件复制一份容量。与历史延迟的派生映射见07。

$$q^+_{ae\omega}=0\quad((a,e)\notin\mathcal Q^+_{\rm qualified});\quad
b^\pm\text{、资格及数量单位在各风险中保持同一物理定义}.\tag{B1R.19}$$

$$\sum_{s\in c}\left(F_{se\omega}+\sum_{l:s(l)=s}L_{le\omega}\right)\le U_{ce}\ (c\in\mathcal C_{phys}),\quad
\sum_{s:n(s)=n}v_s\left(F_{se\omega}+\sum_{l:s(l)=s}L_{le\omega}\right)\le V_{ne},\quad e\in\{0\}\cup\mathcal E^+.\tag{B1R.20}$$

每次到货后的峰值事件也必须检查，不能在“同日先入后出”的日净库存中隐藏溢库。没有证据的库容量纲及数值必须在实例中明确假设，不把source运输size=0用于共享仓储体积。

$$\sum_e y_{oe\omega}\le D_o,\quad y_{oe\omega}=0\ (\theta_e<r_o),\quad y_{oe\omega}\in\mathbb Z_+.\tag{B1R.21}$$

**BTO模式的完整连接**：对最终装配配方$a$和兼容订单类$o$建立活动$a^o$，输出到带订单类标记的成车状态$s_o$；原共享工艺资源在18中对全部$a^o$求和。其批次变量记$u_{aoe\omega}=q^+_{a^o,e,\omega}$。中间组件仍共用，只有最终车身份被限定。

$$u_{aoe\omega}=0\quad\text{若 }(a,o)\notin\mathcal C\text{ 或 }\theta_e<r_o;\quad
b^+_{s_o,a^o}=1,\quad \chi_{s_o,o}=1,\quad
\chi_{s_o,o'}=0\ (o'\ne o),\quad\sum_{a,e}u_{aoe\omega}\le D_o.\tag{B1R.22}$$

默认每批最终装配一辆；多辆批次须显式调整产出及需求系数。BTO基准无风险前整车保护、无不合释放条件的正常成车初始/历史到货、无外购成车捷径。MTS作为独立资格模式，允许兼容成车池化但仍限制交付release，不能把MTS库存拿去证明BTO成立。原订单release缺失时，只能以所有订单揭示时已知的假设冻结；104配置聚合不能未经这些条件认证直接沿用。

$$S_\omega=\sum_o w_o\sum_{e:r_o\le\theta_e\le d_o}y_{oe\omega}.\tag{B1R.23}$$

$$B_{ot\omega}=D_o-\sum_{e:\theta_e\le t}y_{oe\omega}\ge0\quad(t\ge r_o).\tag{B1R.24}$$

$$\operatorname{Late}_{o\omega}=\sum_{e:\theta_e>d_o}y_{oe\omega},\quad
\operatorname{Unmet}_{o\omega}=D_o-\sum_e y_{oe\omega}.\tag{B1R.25}$$

逐期积压、迟交和期末未交分列记录，不在主目标重复处罚。类部分服务是若干辆完整车，不是零件或分数辆服务。

## F. 正常计划与历史在途的独立模式

令$\mu_{ja}$为计划行$j$对活动$a$产出流的计量系数。实例事前选择$\mathsf{PLAN}\in\{\mathsf{FIXED},\mathsf{UPPER}\}$，不随风险更换。

$$\sum_{e\in E_t}\sum_a\mu_{ja}q^+_{ae\omega}
\begin{cases}=\bar f_{jt},&\mathsf{PLAN}=\mathsf{FIXED},\\\le\bar f_{jt},&\mathsf{PLAN}=\mathsf{UPPER}.\end{cases}\tag{B1R.26}$$

两者是独立模型解释。FIXED是同一日总活动的硬等式，可能与中断容量矛盾；UPPER允许风险后少做。不能把UPPER说成已复现原文固定计划，也不能把FIXED不可行静默修为UPPER。若真实含义是“承诺下界+额外任务”，需独立证据与后续规格，不混进本轮任一模式。XLSB真实语义仍为数据问题，数学模式分离不等于该证据已经关闭。

$$\tilde t_\ell(\omega)=t^0_\ell+\ell_{a(\ell)}+\Delta_\ell(\omega),\quad
H^N_{se}(\omega)=\sum_{\ell:s_\ell=s}v_\ell\,1\{e=\operatorname{arrival}(\tilde t_\ell(\omega))\}.\tag{B1R.27}$$

每条历史批次唯一ID、一次到达；延期不销毁，不把其同时记成期初库存与到货。历史在途接口只选揭示时仍在途的批次；名义已在$0$前完成的记录不再次注入追索，其边界以正常盘点$N$为准，不能将过去到货再加一次。$\tilde t>H$进入历史期末管道。纯运输启动中断使$\Delta=0$，只有单独启用历史在途延迟接口才改变到达，映射见07。

## G. 不完全追索、目标与政策集合

$$q^-_{ae\omega}=q^-_{ae},\quad J_{le\omega}=J_{le},\quad X_{l\omega}=X_l;\quad
\xi=(X_l)_{l\in\mathcal L}\text{ 为批次充分状态候选}.\tag{B1R.28}$$

所有第一阶段资格、计划模式、成本和资源均事前固定。两阶段假定揭示时整个风险轨迹已知；本规格不是逐期观察未知未来的多阶段模型。

$$Q(\xi,\omega)=\begin{cases}\max_{y,q^+,F\in\mathcal Y(\xi,\omega)}S_\omega,&\mathcal Y(\xi,\omega)\ne\varnothing,\\-\infty,&\mathcal Y(\xi,\omega)=\varnothing.\end{cases}\tag{B1R.29}$$

$$\mathcal P_R=\{p\in\mathcal P^-:\mathcal Y(\xi(p),\omega)\ne\varnothing\ \forall\omega\in\Omega\},\quad
V^*=\max_{p\in\mathcal P_R}\min_{\omega\in\Omega}Q(\xi(p),\omega).\tag{B1R.30}$$

不可行不是0服务；$\mathcal P_R=\varnothing$时报告鲁棒不可行，无可报告最优政策。各采购、活动量须有有限可证界；有限时域整数物理变量有界、非空时最大值可达。若输入含无界免费外购或未定义资源，不属于可执行实例。

$$\max\eta:\ p\in\mathcal P^-,\quad
y_\omega,q^+_\omega,F_\omega\in\mathcal Y(\xi(p),\omega),\quad\eta\le S_\omega\quad\forall\omega\in\Omega.\tag{B1R.31}$$

$$C^*=\min C_{\rm prep}(p):\ p\in\mathcal P_R,\quad
\exists y_\omega,q^+_\omega,F_\omega\in\mathcal Y(\xi(p),\omega): S_\omega\ge V^*\quad\forall\omega.\tag{B1R.32}$$

$$\mathcal P^*=\{p\in\mathcal P_R:\min_\omega Q(\xi(p),\omega)=V^*,\ C_{\rm prep}(p)=C^*\}.\tag{B1R.33}$$

$$\underline X_s=\min_{p\in\mathcal P^*}\sum_{l:s(l)=s}X_l,\quad
\overline X_s=\max_{p\in\mathcal P^*}\sum_{l:s(l)=s}X_l.\tag{B1R.34}$$

范围不表示所有独立端点可共同取得。正成本无epsilon词典序；成本相同的政策保持多重最优。完整最优集合未求解。

## H. 不确定性、有效界与聚合

$$z_\nu\in\{0,1\},\quad\sum_{\nu\in\mathcal R_k}z_\nu\le1,\quad Az\le b,\quad
\sum_\nu\varpi_\nu z_\nu\le\Gamma\quad\text{仅启用预算模式时}.\tag{B1R.35}$$

$$\omega=\Phi(z)=\bigl(C^{\rm supply}(z),C^{\rm prod}(z),C^{\rm depart}(z),
(\tilde t_\ell(z))_\ell,(\rho_{lt}(z))_{l,t},(O^N_{ht}(z))_{h,t},\mathcal Q^+_{qualified}\bigr).\tag{B1R.36}$$

$\Phi$各分量在07完整定义：同一源通过同一关联矩阵作用于多个接口；历史延迟与预置释放不由启动能力隐式替代。未启用接口固定名义值；B1不新增需求不确定性。B0 U0及原参数不改动。

$$\Omega_F=\{\Phi(z):z\in\mathcal Z\}/\sim,\quad
\omega\sim\omega'\iff\mathcal Y(\xi,\omega)=\mathcal Y(\xi,\omega')\ \forall\xi\in\operatorname{proj}\mathcal P^- .\tag{B1R.37}$$

比较全部参数/资格/延迟/累计floor函数，不只比较某政策下RHS。支配删场景还需保持鲁棒可行性：无证明不能仅因该场景Q较大就删除其硬约束。

对时间展开状态$v$取非负势$\pi_v$，每个内部活动/持有弧的加权产出不大于加权投入，每个目标交付的取走势至少为$\gamma_{oe}$。令$A_\pi(\xi,\omega)$为**一次计入**期初自由资源、锁定释放批次、历史到货和受有限配额约束的新采购势的上界，则

$$\sum_{o,e:\theta_e\le d_o}\gamma_{oe}y_{oe\omega}\le A_\pi(\xi,\omega).\tag{B1R.38}$$

已形成总成按其嵌入物料势计入，不能只数自由叶库存；锁定批次只数截止前可达释放，不再加同一$X^L$；历史每批一次。完整构造、有效性证明、整数强化及失效反例见05。普通势界是守恒/LP对偶结果，不声称新算法。

$$y_{ge\omega}=\sum_{o\in g}y_{oe\omega}\in\mathbb Z_+\quad
\text{仅当完整BOM、物理与订单资格、release/due、风险、费用和身份限制均同质}.\tag{B1R.39}$$

该条件下可逐辆反聚合；BTO最终活动同步聚合，不能只合并交付而保留错误的成车池。批次锁定属性不同不能仅按物理SKU合并。

## I. 终端状态充分性与不完全追索的处理

**PROVED，适用条件明确；NOVELTY_UNKNOWN**：若所有保护作业在揭示前完成、无跨界资源占用、所有风险后输入是固定数据与$\xi$的函数、释放后物料属性完整、无未记录订单承诺/有效期/资金联动，则同一$\xi$的两条准备轨迹给出完全相同的$\mathcal Y$与$Q$。证明：16–27所有变量、系数与边界逐项相同。因此物理总量$\sum_gX_{sg}$一般不充分，批次状态$\xi$在这些条件下充分。

准备费用不一定由$\xi$唯一决定：不同准备时刻可有相同终端库存和不同暴露。Direct保留轨迹；若以后只保留终端状态，必须使用形成最小费用$\phi(\xi)=\min\{C_{prep}(p):\xi(p)=\xi\}$和可形成域，不能任选一条轨迹费用。若允许跨界在制/在途、剩余后期能力依赖准备或订单承诺依赖轨迹，应把它们加入终端状态，不能照用本命题。

有限场景生成只在精确求解假设下有条件有限收敛：先找不可行场景并加完整硬追索块；政策可行后才比较服务上下界。没有整数可行性证书时标UNKNOWN，不记0服务；不直接用LP Farkas可行替代整数可行，也不把LP对偶割当成精确整数最优性割。固定计划导致全域不可行时应报告，不静默增加报废/松弛变量。具体安全逻辑在01审查报告。

## J. 输入依赖与冻结边界

本模型明确两种计划模式、BTO/MTS资格和独立风险接口，而不替实际案例选择缺失数据。“到货→作业→交付”及逐事件峰值库容是日内计量约定，不添加正驻留时间；若真实交叉装卸使用不同净库容口径，需另审其事件/库容定义，不能用任意事件顺序制造位置优势。共有39组修订公式；逐式原/新表达、原因、状态和源行号由03索引与01审查CSV给出。数学整改闭合不等于真实经济数据闭合、B1实例冻结、正式求解器验证或创新性已获证实。

# Phase 5B · PASS_PHASE5B_EXACT_60_OF_60

2026-12-13，codex/v301-phase5b-analytical-benchmark。父提交 17540a35749c5e95219912850e8dec960311e482。交付版本可用 git log -1 --format=%H -- docs/v301_phase5b/README.md 定位。合成受限实例，不代表完整 B、案例 A 或真实企业。原创性 UNKNOWN。

[审查、理论与证明](review.md) · [127项测试](preflight.txt) · [正式配置与清单](execution.json) · [一次授权](authorization.json) · [执行结束](../../experiments/results/v301_phase5b/closed.json) · [逐调用账本](ledger.csv) · [全部情景轨迹与日资源](scenario_flows.csv) · [英文表格](tables.md) · [文件哈希](SHA256SUMS.txt)

## 认证范围

清单内 config 与 5A 候选一致，configuration_delta 为空；配置保留默认禁用，独立授权仅作用一次。20 组建模，按序60次实际调用，60 OPTIMAL，0重试、0额外调用、无剩余额度。授权已关闭。没有重跑 G1/G2。版本 13.0.1，Runtime 累计约0.234秒，仅求解器报告时间。最大绝对目标与未取整界差约 3.55×10⁻¹⁵，报告相对 gap、最大整性、边界、约束及精确整数回代残差均0。L3 原始刻度除16，其他层除1。

[执行代码](../../scripts/v301_phase5b.py) 按真实回代目标加锁，初始模型和后续实际矩阵摘要分开记录。各编号的 reserved、returned、certified、log、sol 位于[原始目录](../../experiments/results/v301_phase5b/)。[只读复核程序](../../scripts/v301_phase5b_results.py) 重建矩阵，核对原始解、回执、前驱和哈希，逐行回代并按事件恢复所有库存、费用及交付。三级分别获得求解器全局认证、独立回放和[受限终态投影枚举](../../scripts/v301_phase5b_math.py)一致证据，每层20/20。投影证明使用日3恢复和JIT路径，未枚举全部跨期轨迹。联合解的逐情景值仅为该次物理轨迹，不标为固定政策精确 Q。没有固定政策、额外库存范围或 POST 费用求解。

## 结果与机制

|k|L1与L2最优形态|L3最优形态|OPEN 返回 (g,a,b)|按期车辆|积压车辆日|PRE|混合增益|开放增益|
|---|---|---|---|---:|---:|---:|---:|---:|
|0|P2|P2|(0,2,2)|2|26|7|−1|0|
|1|P2、P3|P3|(2,1,1)|2|26|6|0|0|
|2|P3|P3|(2,1,1)|3|25|6|1|1|
|3|P1、P3|P1|(4,0,0)|3|25|5|0|0|
|4|P1|P1|(4,0,0)|4|24|5|−1|0|

所有 OPEN 逐级值等于三域词典序包络（15/15）。最佳保障均正，零保护不在这些 OPEN 最优面上。形态集合由各域目标前缀判别，不根据代表解推断向量唯一。混合增益以 P3 减两纯策略最大一级值，开放增益以 OPEN 减同一基准，后者等于前者正部。

- k=0 时首日不能加工，必须预制。两类各2使任一开放分支当天可用2件，另一分支的两件在日3交。严格混合至少占用一个通用名额，专用最小侧至多1。
- k=1 时 P3 两类各1加首日改制1，与 P2 同保2，另2辆日3交。P3 少提前加工两件，节约1单位 PRE（7→6）。两个情景日3实际交付的品种构成不同，见轨迹表。
- k=2 时 P3 两件 G 全部随情景转向开放品种，与已备该品1件共同按期交3辆，另一件日3交。P1 受首日加工2限制，P2 受均分限制也只有2。两纯域均无等价一级解，绝对增益1，相对50%。
- k=3 时 P1 首日加工3，另1件次日加工，日3交。P3 同保3，代表解为3件 G 加1件专用。两者 BD=25，PRE 由5.5降至5使 P1 胜出。k=4 时 P1 全部随情景转向开放品种，4辆按期交付。P3 至少锁住1件，在相反情景至多保3。
- BD 未打破一级平局。受限面板每域均有四件全备的一级最优计划，二级达 $28-z_1$。日3恢复使其余可用件仅迟一天，另4辆缺料各计6天。该性质依赖恢复、无新增补给及尾窗。三级选择来自同价采购4、运输1、零负日持有和每件增量加工0.5；POST改制未进入 PRE，不推断总成本节约。
- 最大绝对增益为 $\lfloor(N+1)/4\rfloor$（D≥N≥2），含全部峰点和需求截断的证明见审查。20个实例仅覆盖 N=D=4。N=3 时可达100%，50%没有普遍上界意义。

## 下一阶段建议（未执行）

优先保持风险结构、日历及单位费率，按每个终态的最低形成支出 $(5n+2m)/4$ 预注册预算断点及相邻区间，再与 k 交叉。这里 m 为专用数量；当前预算8大于满配最高JIT费用7。先区分买不到四件和买得起四件但无法充分提前加工，再考虑独立改变 PRE 加工配额。保留不可行、零库存、平局和负值。共同运输瓶颈、尾部补给或需求截断需另行验证，不能从该机制识别试验推断一般网络的库存优势。

## Figures · restricted synthetic Case B

1. [Worst-case OTD](figure1.pdf) · [PNG](figure1.png) · [CSV](table1.csv). Markers offset within each integer capacity to show ties.
2. [Inventory composition](figure2.pdf) · [PNG](figure2.png) · [CSV](table3.csv). One certified open-policy solution per capacity.
3. [Service gains](figure3.pdf) · [PNG](figure3.png) · [CSV](table4.csv). Both series use the stronger pure policy as reference.
4. [Transitions](figure4.pdf) · [PNG](figure4.png) · [CSV](table5.csv). Split cells retain ties. Each level includes prior locks.

[Python source](../../scripts/v301_phase5b_figures.py). Full-width 7.1 in, vector PDFs and 400 dpi PNGs. No smoothing, replications or statistical inference.

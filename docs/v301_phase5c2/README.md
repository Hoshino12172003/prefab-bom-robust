# Phase 5C-2 · PASS · 320/320 分类认证

2026-12-13，codex/v301-phase5c2-budget-capacity-exact，父提交 f8bf4aef4b3d6609eebd5168f2644e4346daeee9。受限合成 Case B。提交可由 git log -1 --format=%H -- docs/v301_phase5c2/README.md 定位。**执行授权已关闭**，没有启动 5D。

[协议及区间证明](protocol.md) · [独立复核代码](../../scripts/v301_phase5c2_review.py) · [139项测试](tests.txt) · [正式清单](execution.json) · [授权记录](authorization.json) · [关闭记录](../../experiments/results/v301_phase5c2/closed.json) · [执行器](../../scripts/v301_phase5c2.py) · [认证实现](../../scripts/v301_phase5c2_results.py) · [SHA-256](SHA256SUMS.txt)

## 证据及判定

[320行结果](results.csv) 的 instance 含十六分之一单位预算刻度，如 B76 表示4.75。source 指向真实直接来源或本格解析记录。库存为一套达界解，不声明向量唯一。所有求解器联合轨迹均不代表单情景独立最优 Q。

|类型|组合数|证据|
|---|---:|---|
|DIRECT_NEW|66|[198次三级调用账本](ledger.csv)及[日志和实际解](../../experiments/results/v301_phase5c2/)|
|DIRECT_HISTORICAL|20|[5B 历史账本](../v301_phase5b/ledger.csv)，核验原始哈希与矩阵，新增调用0|
|CONTAINMENT_CERTIFIED|194|[父证书与子矩阵](containment.csv)，每格均检查父三级认证、实际支出、相同非预算矩阵、变量及完整追索回放、三级目标与锁|
|ANALYTICAL_INFEASIBLE|20|P3 预算低于3，目标值留空|
|ANALYTICAL_ZERO|20|仅空库存可行，三级完整回代 (0,48,0)|
|UNRESOLVED|0|无待认证格|

原186次计划经人工明确追加4组三层，共198次。新增调用198/198 OPTIMAL，逐级只锁真实认证值。相对 gap、整数、约束及变量界最大违反均为0；未取整界的最大绝对差 7.11×10⁻¹⁵，低于1e−8。累计 Runtime 约0.970秒（不含建模与认证）。原始日志、SOL、返回向量、矩阵及逐级证书全部回核。编号 n 对应 n.reserved.json、n.returned.json、n.sol、n.log、n.certified.json。每份父证书的三个哈希按 L1/L2/L3 排列，由新旧账本定位。签名为机器生成的记录完整性校验。没有重试、数值异常、额外求解或历史改动。300个可行格的三级目标与独立投影一致，20个不可行格与最低形成费一致。80组的三个前缀均与开放域包络相等。理论比对是附加交叉检查，未用于替代父证书。

## 关键点

下表按 P1、P2、P3、OPEN 顺序，D 为本次真实求解，C 为已回代的包含证书。实际解见 [结果](results.csv) 和 [80组策略分区](regions.csv)。

|k|预算|OTD 四元组|证据|OPEN 的 BD / PRE|解释|
|---:|---:|---|---|---|---|
|1|3.50|1,1,1,1|DCCD|37 / 2.50|三域同保1，成本选纯通用|
|1|4.75|1,1,2,2|DCDC|31 / 4.75|P3 直接得到 (1,1,1)，多保1辆，相对100%|
|1|6|1,1,2,2|CCDC|26 / 6|P3 直接得到 (2,1,1)，多备一件降低积压|
|1|7|1,2,2,2|CDCC|26 / 6|P2 直接得到 (0,2,2)，追平前两层，较混合多花1|
|2|5.50|2,1,2,2|CCDD|26 / 5|P3 与 P1 平局，纯通用支出更低|
|2|6|2,1,3,3|CCDC|25 / 6|P3 直接得到 (2,1,1)，两通用随情景分配，专用再保1辆|

每个 k 下 OPEN 的一级值随预算非递减。P3 相对于两纯域最佳值的差可以下降：k=1 从0到1再回到0。严格领先区间为 k=1 的 [4.75,7) 和 k=2 的 [6,+∞)，其余 k 无。左闭右开和超出8的部分依据[解析区间](protocol.md)与全部物理最低费用点，数值只验有限网格。k=2 时每种纯域即使预算无限也只能保2。k=4、预算5，强制混合只能保2，纯通用可保4，负增益−2。开放域增益是混合增益的正部，混合不可行时其差记空、开放增益为0。纯保障为0时不报百分比。P1/P2 同含零点，双域并列不一定有两种不同实物。

### 延期机制

80组中 **11组** 在第二层缩小了最优策略域集合，**17组** 在第三层再缩小。按策略域前缀计，不是独立统计重复。k=1、预算3.75时三域均保1，纯通用可形成3件，纯专用和混合只能形成2件，最坏 BD 为32、37、37，二级选出纯通用。k=0、预算4.75时专用与混合均保1，混合多保留一件可日1再加工的 G，BD 从37降到32。

在两品各4、末期日7、截止日2、所有 n 件能在日3前含当日交付、没有额外来源时，最坏情景至少8−n辆各欠6日，其余 n−v 辆各迟1日。按日0加工、日1发运及尾部日1加工日2发运、日3终装恢复构造可达界，故二级最优 $BD=48-5n-v$。在给定 v 下，二级偏好最大 n。5B 所有策略可备4件，故退化为28−v。有限预算时 n 不再固定，BD 不能仅由 v 决定。这一等式不约束所有任意可行轨迹。

### 能力与预算

[目标最低预算](minimum.csv) 以 OPEN 首个达标网格结合理论界认证。q=2 时 k=0,1,2 对应7、4.75、2.5，每增加一单位节约2.25标准化准备单位。该表可达 OPEN 门槛均为 C，部分同点的具体策略另有直接记录。预算上限、达到 q 的最小费用和三级实际支出不同：k=1、预算7时保2至少4.75，三级花6。未核算 POST 货币成本，不能推断总运营节约。

## English figures

All panels show restricted synthetic inputs. Heatmap columns are discrete grid points. Steps include the left endpoint and exclude the next; the last marker is B=8. Marker fill denotes evidence, not interval closure. No extrapolated solves or smoothing. D new Direct, H archived Direct, C containment, Z analytical zero, X infeasible or unreachable as specified. No unresolved cells. [CSV](regions.csv) lists four evidence codes in P1/P2/P3/OPEN order; the status of a comparison depends on all four. L1, L12 and L123 use domain digits, e.g. 23 means a tie between P2 and P3.

|Figure|Vector|Raster|Data|
|---|---|---|---|
|1. Optimal policy domains|[PDF](figure1.pdf)|[PNG](figure1.png)|[CSV](regions.csv)|
|2. Strict mixed-inventory advantage|[PDF](figure2.pdf)|[PNG](figure2.png)|[CSV](regions.csv)|
|3. Worst-case OTD under OPEN|[PDF](figure3.pdf)|[PNG](figure3.png)|[CSV](regions.csv)|
|4. Mixed advantage; markers identify P3 evidence|[PDF](figure4.pdf)|[PNG](figure4.png)|[CSV](regions.csv)|
|5. Minimum preparation budget|[PDF](figure5.pdf)|[PNG](figure5.png)|[CSV](minimum.csv)|
|6. One optimal OPEN composition and PRE expenditure|[PDF](figure6.pdf)|[PNG](figure6.png)|[CSV](results.csv)|

[绘图脚本](../../scripts/v301_phase5c2_figures.py) 仅读取已认证表。图为矢量 PDF 及400 dpi PNG。后续建议优先考察恢复时间和共同配套瓶颈是否破坏上面的 BD 关系，并独立区分用途承诺与可调整用途。不外推到完整 B 或真实网络，不主张原创性已确认。

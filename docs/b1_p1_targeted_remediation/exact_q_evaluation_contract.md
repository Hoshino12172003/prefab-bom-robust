# 精确Q静态评价契约

## 三类服务值

$$Q(x,\omega)=\max_{y_\omega\in Y(x,\omega)}S(x,y_\omega),\qquad V(x)=\min_\omega Q(x,\omega).$$

鲁棒第一层目标$V^*$、鲁棒代表解实现的$S_\omega$、固定完整政策的$Q(x,\omega)$分别记录。max–min仅要求各$S_\omega\ge V$；非最坏场景无须达到其独立最优。`execute_layers`成功输出的`scenario_services`明确标为`ROBUST_SOLUTION_ACHIEVED_SERVICE_NOT_EXACT_Q`。

冻结T3左政策的精确预期是$(2,3)$，但服务2、成本3的合法鲁棒见证可返回$(2,2)$。后者不能证明风险并列。该反例已纳入测试，未改动原词典序经济目标。

## 调用契约与身份

1. `src/prefab_b1_p1/exact_q.py:29`：传入已构建原模型、全部且仅PRE列的精确整数赋值及非空来源身份；检查有限界、所有准备平衡/库容/配额/预算/终端固定行。输出实例哈希、PRE约束签名、完整$q,J,X$及政策ID。政策快照本身不是Q认证。
2. `src/prefab_b1_p1/exact_q.py:50`：验证政策哈希、源实例和准备约束一致，仅选一个已知情景；固定每个PRE列，保留同一物理/费用预算约束，只设置单情景服务最大化。风险后用途分配仍可按情景调整。原鲁棒模型及其两层目标不变；独立Q规格没有再次优化准备费用。
3. `src/prefab_b1_p1/exact_q.py:73`：一次注入式session调用，先保存原记录。只有OPTIMAL、gap=0、完整整数见证、原始有理系数行及固定PRE行无残差、目标与界匹配，才可输出`EXACT_Q_CERTIFIED`。同时保留政策、情景、模型身份和原记录。TIME_LIMIT、MEM_LIMIT、SUBOPTIMAL、UNKNOWN等保留NULL；不可行是`FIXED_FIRST_STAGE_RECOURSE_INFEASIBLE`且Q=NULL，绝非零服务。

`eta`为鲁棒辅助列，并非物理第一阶段决策；单情景规格保留它不改变服务最大值（可取0）。所有PRE物理列均由显式等式固定。越界、缺失列、POST混入、改动来源或准备轨迹均拒绝。

## 独立8次补充协议

|实例|固定PRE列数|R1预期Q|R2预期Q|验证目的|
|---|---:|---:|---:|---|
|T3_flip_left|13|2|3|左政策风险关键性|
|T3_flip_right|13|3|2|与左政策构成严格翻转|
|T3_shared_mask|13|1|1|共同组件遮蔽|
|T3_third_cap|13|2|2|第三物料截断|

完整政策ID、来源见证SHA、单情景模型SHA与预期值在`t3_exact_q_supplemental_manifest.csv`，政策快照和模型规格在`supplemental/`。依据为原冻结实例、B1-R T3性质及独立有限枚举`docs/b1_p1_independent_acceptance/finite_reference_audit.json`。本轮重跑该独立枚举35例，结果保持一致。

原213次清单没有这些“固定全部PRE + 单情景独立max服务”目标；原T3鲁棒调用不能复用为独立Q最优性证书。可认证求解结果复用数0。精确Q补充上限8次，每个单元一次，不加入Gate 1的44次。参数继承原T3协议（单worker、Threads1、Seed0、30秒、软1GB/硬2GB、gap0和原容差）；这些是求解器环境限制，不保证Python进程总内存。

补充协议`execution_authorized=false`且`live_entry_not_enabled=true`。本轮仅生成静态规格和注入式mock认证分支测试，没有真实Q求解标签，没有启用额外实求解入口。后续需独立复审和授权，不得通过Gate 1执行器自动运行。

## 后续研究接口保护

保留完整政策固定、情景相关共享组件分配、统一预算、独立单情景目标构建能力。服务保障/后悔目标需要独立规格、认证和授权；本轮没有实现后悔决策，亦不据此宣称其原创性或优势。

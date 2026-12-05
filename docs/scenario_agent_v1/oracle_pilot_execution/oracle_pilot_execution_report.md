# Oracle Pilot 正式执行与阻断报告

**ORACLE_PILOT_EXECUTION: BLOCKED**。已按用户授权启动真实执行，首个查询失败后立即停止，没有重试或继续剩余查询。

|结论字段|结果|
|---|---|
|EXACT_MATRIX_CERTIFICATION|PARTIAL：7/98，全部为已有历史复用|
|RISK_ACTIVATION|NOT_EVALUABLE_AS_FULL_PILOT|
|POLICY_DEPENDENT_RANK_VARIATION|NOT_EVALUABLE|
|WORST_SET_SWITCH_FOUND|NOT_EVALUABLE|
|STATIC_CATALOG_REGRET|NOT_EVALUABLE|
|AGENT_V1_1_RESEARCH_DECISION|NO_GO_PENDING_EXECUTION_REPAIR_AND_INDEPENDENT_REVIEW|
|ML_FITS|0|
|FORMAL_CCG_MODIFICATIONS|0|
|EXISTING_V1_MODIFICATIONS|0|

## 授权及真实环境

使用已测试的authorize命令追加独立授权，范围仅91格、无额外重试；原冻结授权文件仍为false。核验2806个来源SHA、冻结协议、runner、query清单和checkpoint目录。Python 3.12.7、Gurobi runtime/distribution 13.0.1，Env.start成功；没有验证完整规模MILP优化的license可用性。启动时可用RAM约15.782 GB、磁盘约207.130 GB。

独立监督脚本仅调用已验收的run_jobs/WorkerBackend，增加首3检查与0.5秒进度更新，不新增求解逻辑。其SHA与用户授权范围保存在execution_authorization_audit.json。原runner和协议文件未改变。

## 首批失败事实

manifest首个待执行查询：K215_C / NR，x=(305,0,0)，query_id=pilot-82dc466824f6671de7a61d26f622cb59b3cd96b02488d9464424db2ac761c747。

Gurobi在worker.py设置model.Params.LogFile时抛GurobiError 10013: Unable to write file。worker_stdout.log保留完整traceback及失败绝对路径。错误发生在add_recourse_block、模型导出和optimize之前，phase=BUILDING；尚未构建完整75810变量MILP，实际fixed-policy/RHS应用与模型残差均未能验收。objective、bound、gap、residual保持NULL；不得补零冒充结果。

license检查的日志路径也出现Failed to open log file警告，虽Env.start成功，license_precheck.log没有生成。两条失败日志绝对路径均含中文；Python写checkpoint成功。路径编码兼容是待核验线索，尚未独立证明根因。本阶段不尝试其他路径、不改变执行器、不再次启动Gurobi。

首批停止规则生效：1次调度/构建前初始化尝试、0次optimize、新精确标签0；首批第二/第三格与其余88格均未启动，共90格从未尝试。执行器墙钟8.250秒，solver时间0秒，监督采样worker峰值RSS=166076416 bytes。该RSS不是绝对峰值保证；冻结3/4 GB仍仅为Gurobi环境限制，不代表整个Python进程内存保证。

失败后用已测试的revoke命令追加撤销记录，当前授权false；原授权及撤销历史均保留。没有使用allow-retry-failed。未更改180秒、Threads1、3/4 GB或任何数值精度参数。

## 矩阵与可比较范围

完整计划仍为14×7=98格。policy_rhs_matrix.csv保留全部98个身份，7格精确历史复用、1格失败未认证、90格未尝试，覆盖率7/98=7.142857%。无重复或冲突认证标签。12个政策尚无同实例精确NR；K644_C与K644_T已有NR。K644_C只有NR和5个风险标签，缺R3_S75；K644_T只有NR，因此完整六风险+NR排序组为0。

不得将失败记录或不完整政策静默移除；完整目录worst set、margin、Kendall、strict reversal、tie transitions、预算/support比较和静态Catalog regret均为NULL/NOT_EVALUABLE。policy_pair_diagnostics.csv保留全部91个policy pair及不可比较原因，不能把NULL解释成没有翻转或没有Agent价值。

## 已有历史标签的局部描述（不是新pilot成果）

只有K644_C的5个风险–NR精确配对可描述。它们全部来自冻结历史复用，没有本轮新增结果。

|风险族|计划风险–NR配对|已有精确配对|正损失|零损失|损失范围（vehicle）|
|---|---:|---:|---:|---:|---|
|L1|28|2|2|0|237–711|
|L2|28|2|1|1|0–237|
|L3|28|1|0|1|0–0|

计划共84个风险–NR配对，当前仅5个可用；表内比例仅针对这5个历史配对，不用于14政策总体推断。L2/L3是否在新mixed policies上仍大量零损失、是否有独立最坏切换、变化是否有实际服务差距及Catalog是否稳定有优势，全部无法用本轮执行回答。

Catalog推荐严格读取原frozen_catalog_baseline.csv，不使用本轮/测试policy真实Q重算分数。catalog_regret.csv保留14个预定推荐，但全部regret=NULL，因为没有完整policy候选集认证。

## 文件完整性与后续边界

intent、worker错误packet、失败checkpoint、worker_stdout与progress均已保留。solver.log/MPS/primal/matrix不存在，属于本次失败事实，不能伪造文件。原worker错误packet在traceback输出前采集stdout哈希，故其中stdout为空文件旧哈希；父进程attempt_artifact_sha256记录最终stdout哈希，最终SHA256清单也记录真实字节。原packet没有改写；该问题必须纳入后续runner修复审查。

115个受保护既有V1、正式模型、冻结协议及preflight文件前后SHA一致。最终sha256_manifest.csv覆盖全部本轮执行产物、报告、监督/报告脚本及7格历史复用来源JSON/log。

下一步需要独立审查日志路径兼容及错误路径哈希时点，重新验收执行基础设施后再明确处理失败attempt的恢复授权。当前不修改受SHA绑定的runner、不自动补授权、不继续求解、不训练Agent，也不合并PR。此次阻断是执行基础设施失败，不能作为支持或反对configuration-aware Agent的实证结果。

# Scenario Agent V1.1 Oracle Pilot Protocol Freeze

- POLICY_DESIGN: **PASS**
- RISK_DESIGN: **PASS**
- NOMINAL_REFERENCE_COVERAGE: **NEED_ADDITIONAL_QUERIES**
- LABEL_REUSE_COMPATIBILITY: **PARTIAL**
- PILOT_PROTOCOL: **READY**
- EXECUTION_AUTHORIZED: **False**

READY表示静态规格、预算和所有单元格处置已明确，绝不表示获准执行。execution_authorization.json默认false；没有pilot执行程序、调度器或自动触发器。

## 政策逐项定义

|policy|C|T|O|budget|investment|utilization|origin|
|---|---:|---:|---:|---|---|---:|---|
|K215_C|305|0|0|5805/19|305|0.998277|PRESET_EXPERIMENTAL|
|K215_T|0|215|0|5805/19|5805/19|1.000000|PRESET_EXPERIMENTAL|
|K215_O|0|0|195|5805/19|11583/38|0.997674|PRESET_EXPERIMENTAL|
|K215_CT|152|107|0|5805/19|5777/19|0.995177|PRESET_EXPERIMENTAL|
|K215_CO|152|0|97|5805/19|57689/190|0.993781|PRESET_EXPERIMENTAL|
|K215_TO|0|107|97|5805/19|57699/190|0.993953|PRESET_EXPERIMENTAL|
|K215_CTO|101|71|65|5805/19|607/2|0.993368|PRESET_EXPERIMENTAL|
|K644_C|915|0|0|17388/19|915|0.999827|HISTORICAL_ENDOGENOUS_AND_PRESET|
|K644_T|0|644|0|17388/19|17388/19|1.000000|HISTORICAL_ENDOGENOUS_AND_PRESET|
|K644_O|0|0|585|17388/19|34749/38|0.999224|PRESET_EXPERIMENTAL|
|K644_CT|457|322|0|17388/19|17377/19|0.999367|PRESET_EXPERIMENTAL|
|K644_CO|457|0|292|17388/19|86777/95|0.998125|PRESET_EXPERIMENTAL|
|K644_TO|0|322|292|17388/19|86832/95|0.998758|PRESET_EXPERIMENTAL|
|K644_CTO|305|214|195|17388/19|34729/38|0.998648|PRESET_EXPERIMENTAL|

K=215/644原design预算，成本(1,27/19,297/190)。C为完整10/6/4电芯kit，T/O为Pack。单support全资本、双support资本对分、三support资本三分，再逐位置向下取整，投资与可行性用Fraction精确核验。覆盖C/T/O/CT/CO/TO/CTO及两预算；C915为实际V1历史Master，T644为Phase32P受约束/消融内生政策，其余包括预设或其他历史policy。未要求代表全部原5政策，缺少其余V1点是局限，不在首轮增加接近K1073_C的样本；没有利用Q挑policy。

## 风险逐项定义

|scenario|family|onset|duration|severity|effective periods|RHS hash|
|---|---|---|---|---|---|---|
|NR|NOMINAL|[]|[]|[]|[]|4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945|
|R1_S25_D7_ABRUPT|L1|[64]|[7]|["1/4"]|[66]|0645a74abb757627eb8eb5e3eb78b70d31c3bb1003581df16abbb90a25e005c6|
|R1_S75_D7_ABRUPT|L1|[64]|[7]|["3/4"]|[66]|97708c9d712448eaa00acc98679696d325da5de732855173b6439f75690e5c38|
|R2_S25_D7_ABRUPT|L2|[64]|[7]|["1/4"]|[64, 65, 66, 67, 68, 69, 70]|92889e502a58c7cf25e62ef4c9ea0d27db9e2405837ee20c4105b1c00f40bf8e|
|R2_S75_D7_ABRUPT|L2|[64]|[7]|["3/4"]|[64, 65, 66, 67, 68, 69, 70]|c4d8fb121ea82aca833ac400b1ad3144795c3eedeb35656e4bff9e23b2faae33|
|R3_S25_D7_ABRUPT|L3|[64]|[7]|["1/4"]|[64, 65, 66, 67, 68, 69, 70]|d2721437c4c0d9c887e72ec96c8c20148d5b4aac295891dcb68f7a391e592932|
|R3_S75_D7_ABRUPT|L3|[64]|[7]|["3/4"]|[64, 65, 66, 67, 68, 69, 70]|719f7758604d7cc14a77ace00a44b9213ec5bfdb3e4611a286074e07177380ff|

完整nominal/disrupted逐键RHS及单位分资源累计损失见frozen_risk_catalog.csv。三族分别两严重度、同onset64/duration7/ABRUPT，NR为空向量；7个有效RHS无重复。L1实际受影响receipt时期可少于声明7天，不能按日历时长假定等物理冲击。所有场景来自已冻结Phase32P，资源、窗口与V3物理结构合法。pilot声明有限七向量不确定集，不声称D7属于原Gamma=2/4/6目录；不改变正式C&CG不确定集。激活/翻转是待检验结果，不是入选条件。

单duration、单onset、单severity之外的两个端点和没有纯battery联合风险限制了外推；本轮是最小单族对照pilot，因此不增加联合场景。后续联合/时序扩展需独立预注册，不能在看过本轮Q后补进同一测试目录。

## 三来源复用与目标实例

480历史fixed-policy、Phase32P全部756调用（170去重）及V1 576调用均参与逐格查找。目标实例固定为Phase32P的fixed-policy add_recourse_block/on_time构建链；只有model_instance_id完全相同且objective/policy/RHS及精确证书一致才复用。复用7，受阻复用格6。不同模型构造/实例ID的历史结果即使Q一致也不直接复用。逐来源拒绝原因见historical_label_reuse_audit.csv。

COMPATIBILITY_BLOCKED指旧标签复用受阻；这些格的最终执行处置已冻结为NEW_EXACT_SOLVE，旧Q不进入pilot结果。故不留待执行时临时降低标准，也不因复用疑问改变数学模型。原有三套数据及其诊断ID均不改名、不重写。每政策NR单独审计，没有NR证书的损失保持NULL。

## 精确执行与证书协议（仅为未来规范）

{
  "version": "13.0.1",
  "Threads": 1,
  "Seed": 20261110,
  "MIPGap": 0,
  "MIPGapAbs": 0,
  "FeasibilityTol": 1e-09,
  "IntFeasTol": 1e-09,
  "OptimalityTol": 1e-09,
  "TimeLimit": 180,
  "SoftMemLimit": 3.0,
  "MemLimit": 4.0,
  "concurrent_workers": 1,
  "automatic_retries": 0
}

版本固定13.0.1（只读安装元数据，不启动license）；新版本须重新审查。固定policy作为数值输入，不重优化x；预期75810 general integer变量、单个完整recourse模型。构建后记录LP/MPS、变量/行/非零数、bounds和参数、代码/网络/固定库存/到货/实际RHS指纹；与冻结source链不符即停。模型逻辑仍为Phase32P，不能改成聚合流、LP、前缀递推或代理目标。

证书要求：status=OPTIMAL，存在incumbent，ObjVal=ObjBound、MIPGap=0，原始bound差记录不得掩盖；整数向量在1e-7内可恢复整数且满足变量bounds，按保存的整数系数/rhs对全部约束逐行精确验证，exact_matrix_residual=0，整数on_time与Q完全一致。须同时保存原始浮点残差；没有完整整数见证不得仅凭日志“optimal”接收。历史复用沿用原已认证证书并记录来源链，不伪造新的solver结果或runtime。

超时、MEM_LIMIT、OUT_OF_MEMORY、INFEASIBLE、数值异常、进程异常和无incumbent均保留attempt记录；未认证Q不作为精确标签或Catalog更新数据，不静默删除困难格。不得放松gap/tolerance追求通过。每新格首次仅一次180秒尝试，无自动retry；进一步尝试必须另行审查预算。

checkpoint：solve前原子保存query intent（protocol/query/model/policy/RHS/source hashes）与attempt UUID，solve后以temp+fsync+atomic replace写结果，append-only attempts ledger；保留solver log、matrix、完整整数primal及SHA。错误退出即使没有解也写状态与错误。

resume：每次启动/worker领取任务前重验独立授权记录、冻结协议/源文件哈希和query清单；只跳过身份及全部证书/文件哈希均有效的已完成格。partial/失败格保持pending，不自动以旧incumbent接续或覆盖attempt；任何重试需明确授权新的attempt预算。还应重查版本、可用RAM和磁盘。授权必须是未来独立的显式用户批准记录，不能自行把本目录false改为true。

result字段及NULL规则见frozen_solver_protocol.json。未来新Oracle数、NR数及预算见pilot_resource_estimate.md。所有结果仍为诊断，训练NO_GO_PENDING_PROTOCOL，不把翻转或静态regret当成ML/C&CG提速证据。

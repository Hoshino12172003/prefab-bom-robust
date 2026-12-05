# Scenario Agent V1.1 intervention-aligned risk-set diagnostic

- RISK_SET_MISMATCH_CONFIRMED: **YES**
- INTERVENTION_ALIGNED_RANK_VARIATION: **NONE**
- CURRENT_POLICY_COVERAGE: **INSUFFICIENT**
- RETRAIN_V1_1_WITH_EXISTING_DATA: **NO_GO**
- NEED_ADDITIONAL_MIXED_POLICY_ORACLE_DATA: **CONDITIONAL**

## 文件与分类边界

请求中的oracle_queries_v3.csv、risk_catalog_v3.csv不存在；没有生成替代同名文件。实际核对scenario_catalog_v3.csv、oracle_calls_v3.csv、y/group/X及25份原始JSON，并与rhs_equivalence_audit.csv逐项核对。分类仅由effective_changes_json的receipt/capacity节点和物料键决定；名称不参与判断。

L1=上游三类电芯receipt，L2=battery-supplier_prod→battery-supplier_inv能力，L3=battery-supplier_inv→zp7能力；仅其单类与纯battery联合进入主集。NOMINAL仅作参考，不进入风险主集。混合场景全部单列排除。OTHER包括纯非battery联合：原给定枚举没有EXT_JOINT，不把Engine+Seat误写为Engine-only。Engine/其他外部风险的角色限制来自本次任务范围，缺少独立risk_catalog文件，不能据此宣称已核验该文件的角色标签。

|risk class|queries|distinct RHS|distinct scenarios|
|---|---:|---:|---:|
|L1_ONLY|13|1|1|
|L2_ONLY|4|1|1|
|L3_ONLY|4|1|1|
|L1_L2_L3_JOINT|0|0|0|
|EXT_ENGINE|21|3|3|
|EXT_GEAR|17|2|2|
|EXT_SEAT|30|3|3|
|MIXED_INTERVENABLE_EXT|44|9|9|
|NOMINAL|13|1|1|
|OTHER|430|17|17|

主集21/576条（3.65%），3 RHS；5政策仍有至少一条标签。各政策查询：{'(0, 345, 0)': 1, '(0, 350, 0)': 7, '(337, 0, 0)': 2, '(354, 0, 0)': 1, '(915, 0, 0)': 10}。915政策占47.62%，原占67.01%。只存在B_RECEIPT_1、B_PROD_4、B_SHIP_4三个主风险，没有纯battery联合标签可新增。

## 完整组定义与可比性

33个原组均为原候选集合上的完整精确查询；过滤后没有任何组保留全部原候选。这里绝不称过滤组仍是原完整组。只有原先32和38候选目录的共4组覆盖事前定义的全部3个battery RHS，可重建为“完整条件子目录组”，覆盖915与350两个政策；重复组折叠后仅2个policy–candidate-set单位、1次policy pair比较。其余9个保留组只有L1一项，另20组为空，均不用于排序评价。若要求原候选集合一项不能改变，则过滤后可评价原组为0。

|policy|original n|retained n|eligible conditional catalog|group identity|
|---|---:|---:|---|---|
|[915,0,0]|4|0|False|group-5c1528dac85d75ccb47cc0b5d12d716f4301fee5af406e85905c5bdc59f63c7f|
|[915,0,0]|4|0|False|group-a9176f27bd9dc013ae504689822bb1e48ca684010ac337035d903f47e4975065|
|[915,0,0]|4|0|False|group-b804b12159088cf8adbdd350354bad53c27f1735b2c3e5d39fa2e935c99c0a04|
|[915,0,0]|8|0|False|group-62dae53d1a70067789f989c9d5bb12be5740713d4b4008e0f0bfe8b1e7a326a1|
|[915,0,0]|8|0|False|group-97f9db5026fccebf5a2c105b649b703896e8beb198eac5baf957d03e10f6db65|
|[915,0,0]|8|0|False|group-54cd22e80d0b133c94ac4644bb102656bad45ed1843e738007410b80b1e99bda|
|[915,0,0]|16|0|False|group-f0c7edd33dd6256f5fb6c4a739e0d3830b4f55c21360fb8df4d558397b4adab8|
|[915,0,0]|16|0|False|group-7d514e41ac1399ab30c6a04c1d0895010aedeb352f32ae757facef9d3838050f|
|[915,0,0]|16|0|False|group-f7ec18822b24437b79d9e60aff64461d86abd939c78e62bfbd51da92fe3151d7|
|[915,0,0]|4|0|False|group-8f7b4198be580e3548c4c8166ca78c77226b48477ccfa9b0802b21deabf00d96|
|[915,0,0]|4|0|False|group-38f8e79fcb088333e23003cc7801620701bd608b41e93b4ea9b037a1e060a947|
|[915,0,0]|8|0|False|group-33ced53664c149330f996a561ee8e69afb282bed4aa2a74c1bc3b51ce0c5abe5|
|[915,0,0]|8|0|False|group-c06d9a3bf1e5865ac91efc7addb0d50f0b3f93e004849a822a0ecdadab36da2e|
|[915,0,0]|16|0|False|group-753d96e88d55465eb16974b925def53a86b3e8467ad1ad303e153489044cf52c|
|[915,0,0]|16|0|False|group-ce7a1eb1705017eb7084f108d49aae5b5a41fd99684e5958387040ffb2b5def7|
|[915,0,0]|16|0|False|group-02f205f605e4ae3a1197045bbbe9069e7f0291c33a09301f66b30d4b87cb7e1e|
|[915,0,0]|16|0|False|group-456fe4f8089a35c4f43a2df828140a25222607279cd86a16cb685e2c0eb0ef9b|
|[915,0,0]|16|0|False|group-fe5f6055d5f55b0489379264ae26abbef09e0e963b09dddf54ac6a258f94df0f|
|[915,0,0]|16|0|False|group-1c827af94b28d76c608af53e0c1f886014f6ec01f74b91ab28afaaf0568b31b1|
|[915,0,0]|16|0|False|group-a636222e6582663cb383c336de14c9ddd9319dba032fd578b381621c8a452481|
|[915,0,0]|24|1|False|group-5bd57672caac5e080cf3b9d70cab7002e48560b46f6476aab5f1b4c4d0566a5a|
|[0,350,0]|24|1|False|group-dc321cfaffe3ed9e43c29b171939ecbbb8fd79ea50511b9307c5bc1d71123c59|
|[915,0,0]|24|1|False|group-d3252c6adfd5b02c9dbdd391f6c068a514a5f3b5a127a65ca1c1bb0e59f353c1|
|[337,0,0]|24|1|False|group-b1f29ce9be72da8bb71ce1a1a78fc188ca2c249b3ee943d8827ff8dd71cbff0a|
|[915,0,0]|24|1|False|group-37c1ce95f7ca8f4240058545c962ddb7a50b3e9a0c1b50edf0c426bd5dede2da|
|[337,0,0]|24|1|False|group-a35be8fbb3f903cab2079211e64e1702ed3824d1261bb9ec410567b6193fbddb|
|[915,0,0]|24|1|False|group-c4170a33df44eaa551eaee09e30ccb64d371e9b558d37d7aaedac6cb3b1d7f21|
|[354,0,0]|24|1|False|group-d71fd2b7d06d4061e38927e3470c587bd07b1009b38ab31bcc27dffc33d36f1d|
|[0,345,0]|24|1|False|group-644b472b20d2b59560be68a5cd8e3df5a08093093d3388bf1a42138270cb082d|
|[915,0,0]|32|3|True|group-41e56f15a00063740c5a31bd1832eb163eae780abbfc97a05d103a39dc86c957|
|[0,350,0]|32|3|True|group-3b19f1c373ad2e10351586301e91c18a8843c903b5f49decce824354cb5d5d05|
|[915,0,0]|38|3|True|group-544ebbd71a340d5e3230aae19e8faad31811562757e3d51f42f0a5313678b49d|
|[0,350,0]|38|3|True|group-992d282f1e295eeea359afac1123d6a130d0550b990d272e5aa9cff8551295b2|

X诊断文件包含原84列及独立身份/状态元数据，不是新的模型X规范；ID不作为模型特征。y保留原组is_worst/dense_rank及原scope，新增diagnostic_*仅用于4个合格条件组，其余为NULL。不得将原组标签直接冒充子目录标签。

## Before / after

|metric|before all original groups|before matched 32/38 candidates|after complete 3 candidates|
|---|---|---|---|
|distinct_rhs|38|38|3|
|complete_ranking_groups|33|4|4|
|distinct_policies|5|2|2|
|worst_identity_diversity|3|1|1|
|mean_pairwise_kendall_tau_b|0.9606565466174178|0.8992085797332563|0.9999999999999999|
|median_pairwise_kendall_tau_b|0.9661826749928129|0.8992085797332563|0.9999999999999999|
|max_rank_reversal_rate|0.023148148148148147|0.019178082191780823|0.0|
|mean_rank_reversal_rate|0.01069036968768861|0.017845921829835368|0.0|
|top3_stability|1.0|1.0|1.0|
|dominant_scenario_frequency|0.6060606060606061|1.0|1.0|
|worst_identity_switch_count|0|0|0|
|risk_family_switch_count|0|0|0|

政策pair只比较完全相同候选RHS集合；重复调用和重复policy–candidate-set折叠。before_all中的嵌套候选目录不是独立样本，其汇总不直接与after作因果比较；中列限定相同两政策，但包含32/38两个嵌套目录（两次非独立配对比较），after则合并为同一三候选目录（仅一次）。不能把候选数32/38→3与政策数5→2混作政策学习改善。逆序率分母为两政策均严格可排序的场景对，任一侧并列不计严格逆序，另记录tie_state_changes。top-3按第三个Q阈值含全部并列；三个候选时Jaccard=1是机械结果，不是稳定性强证据。dominant频率为候选worst tie set包含某RHS的组比例，不按名字去重别名。

所有policy的worst tie set、top3和逐pair tau/逆序/tie变化见diagnostic_details.json，不从不同候选集合拼成假想全目录排名。after只有两个政策可比较，worst均为L1；其Q向量整体相差565辆，L2/L3并列关系保留。无worst identity或L1/L2/L3家族切换。

## 场景数值敏感性

|scenario|observed policies|Q range|population variance|near Q-invariant (≤1 vehicle)|
|---|---:|---:|---:|---|
|B_RECEIPT_1|5|578|51742.96|False|
|B_SHIP_4|2|565|79806.25|False|
|B_PROD_4|2|565|79806.25|False|

Q变动不等于排序变动。方差按不同观测policy等权、ddof=0计算，重复调用不增加权重，缺少的其他政策标签不补零。L1可看5政策的Q，L2/L3只覆盖2政策；不能把单例子集当作5政策排序证据。

## 四个指定场景

|scenario|queries|policy count|original worst count|tie-inclusive top3 count|class|retain|
|---|---:|---:|---:|---:|---|---|
|E_11|13|5|13|13|EXT_ENGINE|False|
|S_4|13|5|0|13|EXT_SEAT|False|
|S_7|13|5|0|11|EXT_SEAT|False|
|BS_OVERLAP|2|2|0|2|MIXED_INTERVENABLE_EXT|False|

逐场景policy清单见special_scenarios.csv。排除原因仅是干预边界：E_11属于Engine，S_4/S_7属于Seat，BS_OVERLAP为battery+Seat。没有因某场景Q太低或“太强”而删样本。

## 归因、Catalog优势与下一步

1. 风险集合组成错配已确认，但不能量化“V1负结果中有多少由错配导致”。仅3.65%查询属于主风险且可比政策骤减，缺少受控数据；不能把组成比例当作因果贡献比例。
2. 只保留L1/L2/L3后，当前可比两政策的worst仍是同一L1，未观察到configuration-aware排序信号。
3. 未重训、未重新拟合Catalog或ML；相同三候选的排序完全相同，现有标签不显示Catalog天然优势明显下降。候选仅3、top3必全中，指标更容易饱和。
4. 原5政策没有OEM正buffer、没有C/T/O混合；合格主目录组更只覆盖2政策，覆盖不足。现有576不能直接进入V1.1正式重训：NO_GO。
5. 建议优先只读恢复现成20个C/T/O/M fixed-policy标签，再单独验证模型/状态/目标/RHS/预算与单位兼容；不要在本任务合并它们。仅当恢复后仍缺独立混合政策、家族切换与足量完整组，才进入另行授权的Oracle采集设计。新增数据需求为CONDITIONAL，不是当前授权运行求解。

可恢复线索：artifacts/v3_phase31r_20261111_202237/direct_fixed_raw.csv，420条、20政策、21场景；420行具OPTIMAL/零gap/相等bound字段。标签['STRESS_TEST_ONLY']、scope=['HISTORICAL_STRESSED_STATE']。该表缺model_instance_id/effective_rhs_id，故同源XLSB不等于可直接合并；本次只盘点，不认证兼容或重建新训练标签。

## 执行约束与溯源

所有输出为DIAGNOSTIC_ONLY。Ridge fits=0；GB fits=0；Pairwise fits=0；Gurobi calls=0；formal C&CG modifications=0。未预测/重评模型性能。diagnostic_provenance.json记录保护的既有V1文件与代码SHA-256、全部新输出SHA和脚本SHA；原数据与结果逐字节不变。

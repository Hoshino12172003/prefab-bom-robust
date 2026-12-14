# Phase 6A-2 | 原始供给、预算与精确压缩

2026-12-13 / 2026-12-14。仅构建、载入、回放和非优化测试。Gurobi 13.0.1，optimize 0，执行授权 false。没有取得正常或中断最优值。历史证书和原始配置未改。

- [供给证明、成本与17项缺口](baseline.md) · [原始行追踪](battery_sources.csv) · [逐日来源与消耗](battery_daily.csv) · [参考策略](reference.csv) · [预算强度](budget.csv)
- [精确压缩和VIN聚合证明](compression.md) · [实测规模](scale.csv) · [每族计数](families.csv) · [模型与政策接口](../../src/prefab_v301_casea/model.py) · [测试结果](tests.txt)
- [原始数据说明](https://data.mendeley.com/datasets/pr3sdy5vp3/1) · [论文](https://doi.org/10.1016/j.ejor.2020.08.005) · [上一阶段参数逐项矩阵](../v301_casea_replay/parameters.csv)

原边界得到独立支持。条件性电池短缺下界为1552辆，未证明是企业实际发生数量。供给受时间截面限制，期间新购无法补进原14日期限。参考预算75.225可构造51包，绝对规模仍小。不能据此推断最优库存、风险净价值或一般网络下混合库存优势。

|同档比较|整数变量|原行 → 现行|原非零 → 现非零|压缩版构建秒|压缩进程峰值 MiB|
|---|---:|---:|---:|---:|---:|
|Small|174048|274383 → 152135|5413601 → 1105052|2.823|203.75|
|Medium|745388|1271407 → 448046|189024896 → 2816251|10.640|638.14|
|Full|1437568|2479165 → 806543|769785121 → 4889234|21.757|1163.89|

Full 删去1,672,622行，减少67.47%行和99.36%非零系数，整数变量减少0。原始 Medium/Full 分别24/97块单独核对，不是原始整体峰值。当前机器能构建整个压缩版；可否在给定时限和内存求解仍未知。不据此启动分解算法。

## 正常改善与中断保护

令 $x$ 为完整 PRE 日期与活动量，未列量为0。固定时包括采购、生产和运输，终端与费用由守恒唯一确定。每条轨迹分别求 $Q_s(x)=\max_{y_s\in Y_s(x)}OTD_s$，$Q_0=Q_{NR}$，$Q_W=\min_{s\in\Omega}Q_s$。NR 属于面板。不可行或未认证不得替代为0。$x_0$ 为全零准备，$x_R$ 为经过三级锁定的鲁棒策略。若有多个最优解，只报告返回策略的分解，不推断全体最优策略。

$$L(x)=Q_0(x)-Q_W(x),\quad G_{normal}=Q_0(x_R)-Q_0(x_0),\quad G_{worst}=Q_W(x_R)-Q_W(x_0).$$

$$G_{risk}=L(x_0)-L(x_R)=G_{worst}-G_{normal}.$$

展开两项损失即得恒等式。若两种改善相同，风险额外价值为0。若正常改善更大则净保护值为负，仍如实报告。该指标是相对于同一既有供给边界的附加压力差，不是对原供应事故的因果估计。

fixed_model 先验证 PRE，再逐项固定包括零量的启动变量，构造单场景 OTD 模型。policy_key 绑定输入、预算及实际计划。policy_scores 只消费外部独立验收的摘要清单，检查原始证据字节哈希和目标界，再逐场景回放。验收清单必须由独立认证程序签出，调用方不能用结果自行背书。该接口自身不能证明求解日志真实或全局最优。gains 输出 Q0_x0、QW_x0、L_x0、Q0_xR、QW_xR、L_xR、G_normal、G_worst、G_risk。另存逐情景 OTD、最坏集合、阶段锁、实花金额、预算利用率（零预算为NA）及期末未交。禁止取联合解非最坏情景值替代上述 Q。

## Phase 6B 候选，未授权

1. 先在 Small 检查求解与回放，再单独审查是否进入 Full。Small 仅首日到期，全部首日2,000辆已有无新增电池保护也足以齐套的物料基础，新增冲击自日3或8才发生。不得以此判定策略无效。Medium 只作规模过渡，最晚截止日6也无法识别运输晚发冲击，暂不列入调用。Full 保留所有竞争，才进行正式机制解释。
2. 两档采用同一预登记规则。BASE 仅替换归一化预算为0、37.6125、75.225，参考活动轨迹分别可达0、25、51包。每档每预算解一次七场景共享 PRE 的 unrestricted 三级问题。先最大化最坏按期，仅锁定实际认证值，再最小化最坏日末欠车日，最后锁定两级并最小化 PRE 支出。先前两层不固定库存向量。零预算所有 PRE 活动费用严格正，故对应 $x_0$。独立核查零量。
3. 每规模9次联合层调用；固定零方案及两项实际鲁棒方案，各自 NR + S/P/T 的 MED/HIGH 共7次独立一级评价，最多21次。相同有效输入与固定方案完成哈希核对后才可免重复，不转用余额。固定零政策的跨预算对照须先证明预算只影响 PRE 可行、POST 参数一致且零计划都可行；不以不同预算下未固定策略互相替代。逐项检查 $Q_W$ 与同政策联合一级一致，BD 取联合认证值，单情景BD不主张最优。Small 候选上限30次，Full 另行授权上限30次，当前二者均0次。暂不运行33个敏感性设置。
4. 开始前另行批准阶段、预算、调用清单、代码哈希、许可证规模、资源上限、数值容差和停机规则。要求持久化预扣额度、前级真实最优证书绑定和完整物料回放；先检查单场景与联合模型的日志及锁身份。要求 OPTIMAL、整数还原、界闭合、可行性与独立目标一致。任何失败、内存压力、界不闭合、重复调用或身份差异停止，保留现场。Small 已具备申请技术验证的模型基础，但尚无正式数值执行授权或冻结运行器。勿将旧控制器的授权转入。
5. 只有未改网络的完整实例才作为公开网络应用证据。须先报告 NR 既有供给不足，再报告额外压力。风险效应不能以总改善替代。不要据单一政策或合成恢复路径提出企业实证结论。

## 复现及版本

从仓库根目录运行。原表置于父目录，使用已有 pyxlsb、psutil、pytest、gurobipy 与本地可用环境，开启断言。计时和工作集为本机单次读数，复现实测应使用独立输出副本，避免覆盖存档。

~~~powershell
$env:PYTHONPATH="$PWD/src"
python -B -m prefab_v301_casea.evidence
python -B -m prefab_v301_casea.measure Small raw
foreach ($size in 'Medium','Full') {
    python -B -m prefab_v301_casea.measure $size stream
    python -B -m prefab_v301_casea.blocks $size
}
foreach ($size in 'Small','Medium','Full') { python -B -m prefab_v301_casea.measure $size compact }
python -B -m prefab_v301_casea.summary
python -B -m pytest -p no:cacheprovider -q tests/test_v301_phase6a2.py tests/test_v301_unified_input.py tests/test_v301_direct_preflight.py
~~~

53项通过，包括13项新增非优化测试。已有阶段分别为 [5C-1 #32](https://github.com/Hoshino12172003/prefab-bom-robust/pull/32) f8bf4aef4b3d6609eebd5168f2644e4346daeee9、[5C-2 #33](https://github.com/Hoshino12172003/prefab-bom-robust/pull/33) e9725ef61f328bfa518a7bf81b277880ed8b792a、[6A #34](https://github.com/Hoshino12172003/prefab-bom-robust/pull/34) a2fbd1c353ebbf2d6d60a8214ca9c6b53c47c09e。6A-2 分支 codex/v301-phase6a2-baseline-budget-compression，以 git log -1 -- docs/v301_phase6a2/README.md 查提交；清单不自哈希。

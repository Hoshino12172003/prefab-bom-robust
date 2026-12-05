"""Render this audit only; preserve all prior reports, inputs, and authorization files."""
import csv,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
OLD=ROOT/'docs/b1_r_integrated_research_audit'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def md(name,text):(OUT/name).write_text(text.strip()+'\n',encoding='utf-8')
def table(name,rr):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
def dump(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':
    p=read(OUT/'verification/parameter_summary.json');hist=read(OUT/'verification/history_integrity.json');enum=read(OUT/'verification/enumeration_summary.json')
    assert hist['passed'] and enum['passed'] and read(OUT/'verification/independent_recourse_checks.json')['passed']
    git=read(OUT/'verification/git_before.json')
    md('economic_parameter_evidence.md',r'''
# 经济参数证据：当前BTO实际使用范围

本轮复读原始12表，并核对 `src/prefab_b1_p1/direct.py` 的 `cost`、`budget`、`exposure`。成本合同是 `FLOW_INCREMENTAL_NO_TERMINAL_VALUE`，不是末端库存总价值之和。

$$C(x)=\sum_{a,t\in PRE}(k_a+\pi_a\ell_a)q_{at}+\sum_{s,e}h_s\Delta_eJ_{se},\qquad C(x)\le B.$$

当前实际系数族为活动增量费用 `a.cost`、活动单位物料期间管道费用 `a.pipeline_cost`、节点库存期间费用 `s.holding_cost`；`budget` 是独立管理/研究输入。未启用缺货货币惩罚，不新增罚金参数。旧 `ALPHA/BETA` 只是相对费用设计别名，已降入P1；`LABOR23` 不是活动批次费用。

|概念|正确归属|来源复核与本轮判断|
|---|---|---|
|新增组件采购|PURCHASE活动每次取得时计一次|原XLSB无价格/货币/支付字段，NULL|
|专用总成价值|材料取得与增量加工累计账面价值|不能在已付组件费用上再收完整Pack价值|
|提前加工|PRODUCTION增量费用|不能用Pack价格减Cell价格直接代替|
|提前运输|TRANSPORT增量费用|缺质量、距离、装载与合同报价；NULL|
|节点持有|互斥物理状态库存×期间|不能与同一批物料在制/在途重复归属|
|在制/在途占资|对应活动的管道单位期间费用|若已有持有率含资金机会成本，必须先拆分；不能再重复加资本项|
|已有正常库存|风险揭示期初正常资源|已经发生的采购不再计新增准备支出；其使用也不自动变为新增采购|
|风险后运营|情景POST活动|当前准备费用表达式只累计PRE，不把风险后费用塞入风险前预算|

已有原件 `docs/phase22_b0_economic_cost_evidence/sources/ANL24.pdf` 及 `ANL22.pdf` 已复核。ANL24印刷p24/PDF27 Table15、Eq1使用2023年美元口径的25和50美元/工时作为工程成本模型的人工费及敏感性设定。它不是当前企业Pack单位加工费。印刷p36/PDF39 Table19包含材料、人工、折旧、管理、研发、融资、利润及保证等；不同总价格的差额不能视为单独加工费用。参见 [Argonne原件](https://publications.anl.gov/anlpubs/2024/01/187177.pdf)。

可以定义正的完整组件套组参考取得费 $a$，用 $k_a/a,h_s/a,\pi_a/a,B/a$ 保持同一单位；电池10/6/4套组不是单个Cell。归一化不产生原本缺失的价格比例。现无可迁移的完整BTO成本比区间，候选数字保持NULL；本轮0/1单位成本仅用于独立标识的合成算例，不是论文行业基准。

若原币种/价格年/物料单位无法统一，则不做混算。没有把美元/kWh换算成任意组件单价，没有虚构汇率、通胀调整或真实货币节省。ECONOMIC_PARAMETER_STATUS=BLOCK（真实案例）；透明参数化费用合同=CONDITIONAL。
''')
    md('risk_parameter_evidence.md',r'''
# 风险来源、实际接口与可迁移性

冻结BTO读入有限 `scenarios`。真实接口见 `risk.py`、`schema.py`、`direct.py`：S接口按采购完成日计供应能力；P接口按资源核计加工占用；D接口限制运输启动；`history_delay` 单独改变一次历史到货日；锁定准备库存由累计释放率产生 $K_{swt}=\lfloor\rho_{swt}X_s\rfloor$。风险揭示时先加入正常初始库存及 $K_{sw0}$，以后只加释放增量。未来供应减少不等于预置物料损毁；运输启动中断不等于已在途延迟。

|证据|原始定位|性质|可支持/不能支持|
|---|---|---|---|
|Toyota订购系统故障、国内工厂停产|2023-09-06公告正文第2–3段|外部企业OBSERVED_DATA|说明共因系统中断；不能推出本案例Pack产能损失比例|
|Toyota分班次恢复计划|2023-08-29公告第1–2段|外部企业OBSERVED_DATA及当时计划|28条线/14厂、次日分班恢复；不是所有资源整日归零或已证实的连续恢复曲线|
|中央发条事故影响|Toyota 2023-11-01财报媒体问答PDF8 Q11|外部官方定性事件证据|供应商事件存在；无本案例组件数量损失和恢复率|
|红海绕行|Maersk 2024-05-08 Key Ports Update第2段|ENGINEERING_ESTIMATE|远东—北欧/地中海市场Q2估计容量损失15–20%；不是本案例T1–OEM公路弧参数|

以上原始网页本轮重新检索核验，原有本地缓存仍保留；URL分别为 [Toyota原因](https://global.toyota/en/newsroom/corporate/39732568.html)、[分班恢复](https://global.toyota/en/newsroom/corporate/39708309.html)、[供应商事故问答](https://global.toyota/pages/news/images/2023/11/financial_results/20231101_financial_results_01_en.pdf)、[Maersk市场更新](https://www.maersk.com/news/articles/2024/05/08/europe-market-update-may)。原件哈希与适用性见逐族台账。不能用新闻数推概率、用日期直接推严重度、用航程增加天数推运力损失。

L1沿用原Phase2.2/U0时必须保留预置组件累计放行语义；本轮未修改U0，且不把旧L1标签自动当作B1所有供应接口。L2/P、L3/D仍需要实际资源ID、名义能力单位、时期、幅度、持续期、恢复数组的联合证据。发生时间和恢复轨迹仅在来源覆盖范围内定位，不能跨企业自动校准。

若以后采用 $\sum_jw_jz_j\le\Gamma$，$\Gamma$ 是明确定义的事件组合预算；不是发生概率，也不是当前schema已启用的数值输入。由预算生成有限轨迹需保存事件—资源映射、全有效RHS去重及互斥规则。本轮没有挑选压力值、增加风险、改事件组合或依据Q反向校准。当前事件证据可用于设计压力测试机制，但不能关闭本案例风险幅度、持续期和恢复校准。RISK_PARAMETER_STATUS=BLOCK（真实资源数值），机制代理=CONDITIONAL。
''')
    md('original_case_data_conflict_resolution.md',r'''
# 原始案例、论文图示与BTO研究版本的边界

本轮用pyxlsb独立读取全部12表，原件SHA256为 `1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e`。逐单元格数值见 `evidence/source_numeric_values.csv.gz`；字段范围、最小/最大值、样例见 `evidence/source_field_checks.json`。

|事实|原件定位|复核|
|---|---|---|
|28,000整车订单|demands第2–28001行，数量C列 `demand_d_npt`，按表头定位|28,000条；不能把VIN编号视为连续物理数值|
|3,003 BEV订单|demands.product_p关联BOM mother=VIN，child=BEV，系数1|3,003，不从风险结果反推|
|28组BEV条件聚合|节点、截止期、完整VIN BOM组合|28；缺订单释放，不能证明BTO精确聚合|
|10/6/4完整套组|BOM mother=BEV的三个非自身子项|精确恢复；自身BEV=1是原始约定，不循环消耗|
|12节点、11弧|nodes、arcs|原件；无虚构替代路径|
|Pack加工/运输能力294|capacity_at_arc!D100:D113及D30:D43，结合起终点和时期定位|对应论文示意70，比例294/70=4.2|
|供应商组件运输放行2058|capacity_at_arc!D134、D141，时期67和74|对应论文490，2058/490=4.2|
|Eq17例子|原论文重构Eq17，与max_flow_product_per_arc!E163，D60，t65|原件22，对照论文40；不能因4.2对所有表统一缩放|
|正常计划|两个max_flow_*表的planned_flow字段|原确定性上界与BTO FIXED等式必须独立解释；无正常PRE已承诺占用表|

第一行的数量字段为demands!C，交期为D；保留表头为权威，避免将列字母误写成单位。Eq17冲突来源同时追溯 `docs/b1_automotive_network_architecture/02_source_paper_model_reconstruction.md`、`docs/b1_r_integrated_research_audit/parameter_source_coverage_report.md` 及本轮原始E163。论文全文本轮仍未取得，70/490/40的论文端定位沿用有身份记录的重构，不能升级为本轮原PDF重读。

四个独立身份：RAW_XLSB_V1=不缩放公开工作簿；PAPER_ILLUSTRATION=论文图/例值（不与工作簿自动一致）；BTO_CASE_CANDIDATE=还须释放、资格、共有库容、费用、准备资源和风险赋值；SYNTHETIC_M3_HAND_V2=本轮有限枚举。四者不相互覆盖或冒充。原件没有采购、增量加工、运输货币费用；transportation_size全零也不证明仓库中物料没有体积。来源性质暂无法确认的公开案例字段标UNKNOWN，而不冒称企业OBSERVED_DATA。

过去总交付26,448/缺口1,552的复现记录只作已存历史资料（`artifacts/v3_phase30_20261111_104032/`），不是本轮新解，也不是BTO风险后校准。未运行复现求解。
''')
    md('p0_parameter_gate_report.md',f'''
# P0参数独立准入

139族已逐项保留，未靠删除未知项提高比例。重新分类：{json.dumps(p['PARAMETER_PRIORITY_DISTRIBUTION'],ensure_ascii=False)}。其中P0共{p['P0_PARAMETER_TOTAL']}族、数值型族{p['P0_PARAMETER_NUMERIC_FAMILY_TOTAL']}；余项为结构资格/ID等非数值输入。P1含容器/标识元数据、未启用的旧ALPHA/BETA别名和BatPaC人工费代理。

五个状态A–E在CSV中分别保存。A匹配仍为55/139，仅为原始登记链中的本地文件SHA；B定位数值27族，C单位/语义核验48族（包括非数值结构单位）；这些集合不能相互替代。P0中来源准入PASS_SOURCE={p['P0_PARAMETER_SOURCE_COMPLETE']}，PASS_DERIVATION={p['P0_PARAMETER_DERIVATION_COMPLETE']}，CONDITIONAL={p['admission_distribution']['CONDITIONAL']}，BLOCK={len(p['P0_CRITICAL_BLOCKERS'])}。PASS_SOURCE包含源ID字段，只说明定位完整，不说明经济数值已校准。直接支持当前BTO物理量的明确推导2族；聚合组仍有释放限制。

P0_PARAMETER_VALUE_TOTAL={p['P0_PARAMETER_VALUE_TOTAL']}，定义为非ID原始数值单元格（含时期索引），不等于独立估计参数数，也不等于已赋值BTO实例系数数。MODEL别名和三项派生摘要不重复计入。单元格列名、地址、数值和原件SHA全部保留压缩明细；原始数值不重新拟合。

来源性质分布：{json.dumps(p['PARAMETER_EVIDENCE_DISTRIBUTION'],ensure_ascii=False)}。公开案例的来源观测方式未有直接证据，故大量UNKNOWN并不表示原件不存在；同样不等于可以将所有未知项选为研究假设。

关键阻塞共{len(p['P0_CRITICAL_BLOCKERS'])}个登记族，完整ID见 `verification/parameter_summary.json`。它们归并为：BTO释放；正常FIXED/UPPER解释；有限供应与批次归属；共同库容/体积；PRE窗口与独立配额；历史占用/到货资格；费用与预算；实际风险能力/累计释放/延迟数组；可证明的有限界。结构已有原始支持但BTO映射未闭合者单列CONDITIONAL，不称其为原始数据完全缺失。

P0_PARAMETER_GATE=NO_GO，限于真实BTO案例参数准入。完整案例尚未实例化，校准覆盖率为NULL（无合格分母），不能报告0/139或55/139“已校准”。独立参数化研究允许明确设计记录，但没有自动补齐正式案例。下一步只宜人工决定哪些参数采用设计因素，以及其单位/物理界/预先冻结范围；本轮未授权求解。
''')
    literature=rows(OLD/'core_literature_matrix.csv')
    complete={'COMMON04','POM21','DELAGE22'}
    section_locs={
      'COMMON04':['§1 pp419–420','§1 pp419–420','§2 pp420–421','§2–3 Eq1–5','Properties1–6 pp421–423','无独立数值实验节；解析短文','§3–4 pp422–423','§5 p423：多期推广及其限制'],
      'POM21':['authorPDF2–5 §1','PDF5–7 §2','PDF7–10 §3, Table1 A1–A8','PDF17 Eq9–12; PDF23 Eq15–16','PDF20–21 Theorems1–2; PDF26–27 Theorems3–4','PDF23–25 §5 Figure5–6','PDF20–22 Insights I–III; PDF26–27','PDF27 §7'],
      'DELAGE22':['PDF1–2 §1','PDF2–4 §2','PDF5–8 §3','PDF9 Eq12/13; PDF11 Eq18; PDF22 Eq25','PDF9–15 Propositions2–10; targeted proofs appendix','PDF16–23 §7 Tables1–6','PDF21 Table4及最优集合跨准则比较','无独立Conclusion标题；PDF23结尾讨论及未来工作'],
      'DELAGE24':['PDF1–3 §1','PDF3–4 §2','PDF5–7 §3','PDF6 Eq3','PDF8 Theorem3/Assumption2','PDF12–13 §5','PDF13讨论','未完整复读末段，保持PARTIAL'],
      'DURACH24':['原件可用，本轮仅目标段落','原件可用，本轮仅目标段落','PDF8–11 §3','PDF11 Eq2，统计模型，不是库存MILP','未给B1对应解析命题','PDF12–18 tables，目标复核','PDF19 §6','PDF20 §7限制，部分复核'],
      'MPC26':['原件可用，本轮沿用目标复核','原件可用，本轮沿用目标复核','PDF5 Assumption5','PDF10–13 convex-hull extended formulation','PDF18 Theorem3','PDF19–35 §5，未逐表重读','算法适用域不等于本BTO','未全节复核，保持PARTIAL']}
    status=[];coverage=[]
    section_names=['Introduction','Literature Review','Model','Mathematical Formulation','Theoretical Results','Computational Experiments','Managerial Insights','Conclusion']
    for r in literature:
        sid=r['source_id'];q=dict(r)
        q['this_round_access_status']='FULLTEXT_SECTION_REVIEWED' if sid in complete else 'PARTIAL_FULLTEXT' if sid in section_locs or sid in ['Q21','MA02','SAWIK21','EJOR26','STRESS25','PROBUST19'] else 'ABSTRACT_ONLY'
        q['fulltext_review_complete']=sid in complete
        q['review_scope']='全部八类证据位置，非逐行校勘/独立复现实验' if sid in complete else '目标段落/公开片段；不得据此断言未取得部分没有相关机制'
        q['acquisition_result']='REUSED_EXISTING_ORIGINAL' if sid in section_locs else 'NO_NEW_MAIN_FULLTEXT; see acquisition_attempts.json'
        q['remaining_gap']='不将新颖性自动升级' if sid in complete else '主文或未读章节仍未关闭'
        status.append(q)
        for name,loc in zip(section_names,section_locs.get(sid,['UNOBTAINED_OR_UNREVIEWED']*8)):
            coverage.append(dict(source_id=sid,section=name,location=loc,status='SECTION_REVIEWED' if sid in complete else 'PARTIAL_OR_UNREVIEWED'))
    table('closest_papers_fulltext_status.csv',status);table('evidence/literature_section_coverage.csv',coverage)
    dims=['BOM结构','产品数量','层级数量','共享组件','库存形态','第一阶段准备','正常生产竞争','风险后追索','风险类型','预算','目标函数','理论结果','参数构造','实验数据']
    bto=['任意资格多投入多产出活动的有限事件图','多产品完整订单，整数履约','多节点多级，但PRE单正资源偏移域','情景POST可分配共享物料','物理形成的组件/中间件/总成/合格下游状态','共享PRE q/J/X、流量计费、合法提前期','专用净PRE配额；不是全部正常订单与准备联合排程','整数情景展开；不完全追索时限定鲁棒可行域','S/P/D能力、历史延迟、累计锁定释放','同一PRE费用<=B','max最坏按期服务；固定最优服务后min费用','T1–T3条件性结构；本轮M3面筛选与反例','公开案例结构+独立参数化，当前真实值BLOCK','35小例和历史221调用，不代表实证校准']
    facts={
      'COMMON04':['2产品5投入装配网络','2','单期库存/事后装配；§5限i.i.d.推广','专用与共同投入，RSx<=S、RDx<=D','事前组件库存，事后用途分配','库存S','非本BTO时间资源竞争','事后活动x','随机需求','成本进入期望利润，不直接等同本B预算','期望利润最大化','Properties1–6：等价、通用性阈值、互补投入','分布与成本/毛利假设','解析短文；无本汽车案例'],
      'POM21':['串联逐阶段物料转换','归一化单产品需求','n阶段','不是多专用产品共享BOM命题','各阶段输出RMI，存于下一阶段','RMI及保留能力','A5正常产能无限；保留能力有限','中断后使用库存/备援能力','A1–A8，指数恢复、单处中断、稀有近似','长期库存/保留/缺货成本','长期期望成本最小化','Theorems1–4：下游承诺与替代/互补条件','Table1及§5明确假设与敏感性','制药合作动机及分析/数值，不是汽车Pack实测'],
      'DELAGE22':['一般两阶段线性收益；应用有多品项及生产运输','多品项/多设施','两阶段而非本BTO多级事件BOM','一般资源矩阵，不给本BTO共享结构专用定理','订货或生产与后续分配','x、后续y；基准x′亦重新选择','Eq25设施生产上限；非本PRE正常计划合同','连续线性追索','RHS或目标不确定性','可在X中约束；不据此声称本库存预算新颖','Eq12绝对后悔；Eq18相对后悔；对比RO','Props2/4重构；Props7/8/10仿射精确条件','§7说明随机实例、预算不确定性构造','Tables1–6；Table4比较原最优集合中对他准则最有利成员'],
      'DELAGE24':['多阶段随机规划框架','数值例3生产设施','多阶段信息逐步揭示','本轮无对应BOM共享命题证据','库存管理应用','非预见策略与可预知Δ期的比较策略','本轮未覆盖该维度完整原文','多阶段可调策略','有限概率树及风险度量','本轮未确认本BTO预算的对应式','Eq1/3, ex-ante/ex-post/Δ regret','Theorem3需要相对完全追索及ess sup','§5明确设计的两例与16场景','PDF12–13管理与数值分析'],
      'DURACH24':['供应关系三元组，不是逐SKU BOM MILP','企业/行业汇总','买方—一阶—二阶','网络关系竞争而非本配方承诺变量','财务库存slack','无本轮证据支持其包含本PRE活动模型','买方竞争对库存缓解效果的经验影响','非追索优化模型','GEJE外生事件识别','非本准备预算','统计财务绩效模型Eq2','经验机制，不能移植为整数BOM定理','Datastream2005–2016/FactSet/BEA过滤','Table1 647 triads,330 unique buyers；非本案例系数'],
      'MPC26':['一般混合整数可调鲁棒结构','不以汽车产品计数','两阶段','无B1特定BOM命题证据','非库存形成主模型','一阶段决策及二阶段整数响应','依Assumptions1–6的链接结构','整数追索的扩展构造','interdiction-type链接','一般X中资源限制','ARO成本目标','Theorem1 convex hull; Theorem3有限终止','§5多个算法测试族','本轮未完整复读数值表，不转成B1提速证据']}
    partial={
      'Q21':{'BOM结构':'Eq1–17的原重构支持多品项嵌套BOM，原PDF本轮未取得','层级数量':'原公开12节点11弧，不能据摘要补替代路径','正常生产竞争':'原计划上界语义，需与BTO FIXED区别','实验数据':'公开XLSB12表；论文/工作簿容量存在差异'},
      'MA02':{'共享组件':'公开正文片段明确共同组件与延迟差异化','理论结果':'公开§4–5摘要说明解析近似及延迟一级准则；具体公式UNKNOWN'},
      'DECROIX13':{'BOM结构':'作者/期刊摘要：单终品一般装配结构','理论结果':'摘要说明系统归约及状态依赖echelon base-stock条件；定理细节UNKNOWN'},
      'SAWIK21':{'第一阶段准备':'公开model/结论片段明确缓解库存预置和多供应组合','目标函数':'公开片段说明成本CVaR与服务CVaR两个stochastic MIP；具体式UNKNOWN'},
      'FORD22':{'第一阶段准备':'摘要确认备援产能、二供及缓解库存','目标函数':'摘要多阶段随机总成本；主文公式UNKNOWN'},
      'CIE24':{'BOM结构':'SSRN摘要：BOM、单来源、多品项多时期','目标函数':'摘要guaranteed-service库存定位与网络成本；公式UNKNOWN'},
      'EJOR26':{'风险类型':'公开摘要供应/生产/运输能力不确定','目标函数':'摘要多周期两阶段随机网络设计；非本库存主目标，详细式UNKNOWN'},
      'IFAC22':{'目标函数':'摘要两阶段最坏相对后悔成本','第一阶段准备':'摘要设施/保护投入；后续恢复/运输，详细式UNKNOWN'},
      'PROBUST19':{'目标函数':'官方HTML§4.4 Eq32情景成本<=相应最优成本的(1+p)倍','预算':'官方HTML§4.1 Eq1为设厂/仓预算，非本物理缓冲准备支出','BOM结构':'HTML§4.1原材料—产品流量；不据未完整读段落判定无嵌套配套'},
    }
    comp=[]
    for r in status:
        sid=r['source_id']
        for j,dim in enumerate(dims):
            fact=facts[sid][j] if sid in facts else partial.get(sid,{}).get(dim,'UNKNOWN：主文或对应章节未取得/未复核')
            comp.append(dict(source_id=sid,doi=r['doi'],dimension=dim,prior_paper_fact=fact,source_locator=r['reviewed_location'] if sid not in section_locs else '; '.join(section_locs[sid]),
              BTO_frozen_model=bto[j],candidate_addition='不能把一般共同组件、RMI定位、RO/后悔差异或最优面筛选单独作新贡献；只检验BOM条件性结构' if dim=='理论结果' else '受冻结BTO接口范围约束，不实施新增机制',
              evidence_status='FULLTEXT_LOCATION_REVIEWED' if sid in complete else 'PARTIAL_NO_ABSENCE_CLAIM',absence_or_novelty_inference='NOT_ALLOWED_FROM_MISSING_TEXT'))
    table('closest_paper_equation_comparison.csv',comp)
    md('strongest_competing_papers.md',r'''
# 最强竞争证据与主动降级

阅读轴：literature-review / full-paper与partial分别登记 / general / equations+contribution / deep。采用ieee-paper-reader的来源边界要求，未拿到原文的不补公式。本轮新增合法原件请求记录见 `evidence/literature/acquisition_attempts.json`；403/404不等于理论空白。

1. **Poursoltani–Delage 2022，OR**，DOI [10.1287/opre.2021.2159](https://doi.org/10.1287/opre.2021.2159)。作者稿PDF9 Eq12已是两阶段绝对后悔；PDF21 Table4更直接比较各原准则最优解集合中对其他准则最有利的成员。这是精确M3的最强方法竞争，而非仅“也考虑了后悔”。本文再限定成本最优面仍属标准词典序筛选；不能独立声称新方法。连续追索的重构/仿射精确条件不自动扩展到本BTO整数追索。
2. **Van Mieghem 2004，Management Science**，[10.1287/mnsc.1030.0197](https://doi.org/10.1287/mnsc.1030.0197)，pp420–423，Properties1–6、Eq1–5。共享组件/专用互补组件与事后用途分配已有明确模型及阈值。本文若保留C3，必须定位于有限准备/风险后工艺限制如何改变承诺，而不是泛称“共享有价值”。
3. **Lücker–Chopra–Seifert 2021，POM**，[10.1111/poms.13286](https://doi.org/10.1111/poms.13286)。作者稿PDF7–10 A1–A8、PDF20–27 Theorems1–4，已给库存形态转换下的定位、下游承诺及库存/备援能力替代互补条件。本文的多产品整数BOM与有限形成约束是待证结构差别；不能再把一般“下游更保护”作为新理论。
4. **DeCroix 2013、Ma–Wang–Liu 2002、Sawik 2021** 是尚未排除的强竞争。官方公开内容已涉及一般装配归约、共享与延迟差异化、多层缓解库存与服务风险准则。主文/公式未获得，相关新颖性继续UNKNOWN。
5. **Poursoltani–Delage–Georghiou 2024**，OR，[10.1287/opre.2022.2429](https://doi.org/10.1287/opre.2022.2429)，作者稿PDF8 Theorem3明确相对完全追索及ess sup条件；本BTO可能不完全追索，不能套信息基准等价结论。

Ford、C&IE和EJOR多周期主文缺口仍保留。作者稿、学位论文和正式论文不是自动同版本：本轮Ford博士论文链接404，不能宣称读到其第5章；搜索引擎片段只作定位线索。SSRN链接返回摘要页/下载403也不是40页PDF已取得。
''')
    md('literature_gap_closure_report.md',f'''
# 文献缺口关闭程度

继承上一轮19条检索、6份本地PDF目标复核的证据记录，不把它们改写为19篇逐公式全文审查。本轮再核验关键官方元数据/合法获取入口，新增具体尝试成功与失败均保存。逐节覆盖见 `evidence/literature_section_coverage.csv`。

完整全文可用不等于本轮全部章节已复核。本轮完成八类证据位置审查3篇：COMMON04、POM21、DELAGE22；短文没有独立数值/结论节时明确说明，不制造不存在的章节。其余原件可用但仅复读目标段落者仍PARTIAL_FULLTEXT。35项理论/全部补充证明没有重新独立复现，不作全面认证。

14个维度×{len(status)}篇={len(comp)}个对比单元；其中UNKNOWN和部分正文单元显式保留，不能用表格行数表示已证实差别数。POM、共同性与两阶段后悔的已知覆盖使C3/C4/C6/C7必须降级。Table4最优面跨准则比较是本轮实质新增的竞争定位。

仍未关闭：DeCroix完整模型/系统归约定理、Ma等全模型、Sawik完整MIP、Ford主文、C&IE预印本/主文、EJOR2026主文、IFAC后悔主文。获取失败不证明本文原创。优先通过合法图书馆/作者请求补齐，不绕过访问控制。

LITERATURE_GATE=CONDITIONAL_GO：可继续来源有界的结构研究；不得发表“首次共享缓冲”“首次服务约束后悔”“首次风险库存定位”等绝对创新声称。全文新颖性准入仍未关闭。
''')
    md('exact_m3_mathematical_audit.md',r'''
# 精确M3：真实BTO目标、基准与非平凡性

## 冻结对象与信息结构
核对 `src/prefab_b1_p1/direct.py` 的 `m.objectives=[('max',eta),('min',cost)]`、`worst_service|w`，以及 `execution.py` 的认证目标锁定和 `exact_q.py` 全PRE固定逻辑。$x$ 包含全部PRE流/事件库存/终端状态；若只固定终端库存，PRE轨迹可能影响费用/资源，不能冒称固定全部事前政策。风险在0揭示；POST整数变量按情景独立，PRE共享。当前BTO，不含MTS，PRE资源核只支持一个正偏移。

令 $X^P$ 为满足准备预算、资格、提前期、库存/库容/配额的有界整数准备轨迹，$Y_w(x)$ 为冻结POST整数追索，$S_w(y)$ 为截止前完整订单加权服务。定义
$$X_w=\{x\in X^P:Y_w(x)\ne\varnothing\},\quad X_\Omega=\bigcap_wX_w,\quad Q(x,w)=\max_{y\in Y_w(x)}S_w(y). \tag{M3.01}$$
不可行的Q是未定义，不能置零。正常FIXED计划可能使 $X_\Omega$ 为空；此时本任务所有最优面/后悔准入BLOCK。完整整车的订单上限和一次消耗保证不重复计服务；权重若非1，Q和后悔均为加权服务单位，不能直接称车辆。
$$V^*=\max_{x\in X_\Omega}\min_wQ(x,w),\quad C^*=\min\{C(x):x\in X_\Omega,V(x)=V^*\},\quad X_{SC}=\{x\in X_\Omega:V=V^*,C=C^*\}. \tag{M3.02}$$
PROVED（条件）：若 $X_\Omega$ 非空、有限且追索有界，则有限最大值存在；其达到点集合非空；再取有限集合费用最小值，故 $X_{SC}$ 非空。整数变量已有有限界，有限事件数；有理费用不破坏存在性。没有证明实际汽车案例已有合格数值，不能无条件宣布其鲁棒可行。

## 完全信息口径
按本轮指令采用自然完整hindsight：
$$Q^*(w)=\max_{x'\in X_w}Q(x',w),\quad R(x)=\max_w[Q^*(w)-Q(x,w)]. \tag{M3.03}$$
$x'$ 重新选择采购/生产/运输/库存准备，保持相同B、W、配额、能力、正常状态和订单；只提前知道实际发生的w。不能增预算、撤BTO释放、提前使用在途。它不是固定PRE后再优化POST的值。非发生情景可行性不附加到自然hindsight，这是信息基准的定义，不是资源增益。上一轮还讨论过共同鲁棒域基准 $\max_{x'\in X_\Omega}Q(x',w)$；本轮将其明确降为不同的可选指标，不混用。两者在本轮完全追索算例中一致，真实不完全追索下可不同。

固定政策精确Q需要独立最大化该情景服务；原max–min整体解中非最坏情景返回的 $S_w$ 仅为可行服务，未保证Q。本轮没有把历史整体场景输出重贴exact Q标签，也没有启动新求解。所有新小例Q均由112项独立发运枚举检查支持（包括复用同一物理实例的记录，不是112个独立实验）。
$$\min_{x\in X_{SC}}R(x). \tag{M3.04}$$

## 四种情况及充要筛选条件
|情况|精确M3作用|结论|
|---|---|---|
|A 唯一原政策|可行集合单点，不能改变政策|N3；NO incremental policy gain|
|B 多政策、R相同|保留全部，不能保证不同运营选择|N2；风险翻转也可与此共存|
|C 多政策、R有严格差异|删除R较大成员，保证面内最小R|P1；只是lexicographic regret tie-breaker|
|D 变量标签不同、运营等价|若Q向量/费用/轨迹运营效果等价，R也相同|N4；不把变量对称称管理创新|

PROVED：精确M3严格缩小原最优面当且仅当该面上的R不是常数。若按运营等价关系取商集，只有不同等价类间R不同才可能有运营意义。证明：有限集合最小值的达到集合是原集合真子集，恰当且仅当有成员R严格大于最小值。此为标准最优集合筛选性质（KNOWN_RESULT），不是BOM新理论。即使真子集，原模型本来也允许最佳成员，不能与一个任意坏代表比较后声称提高了原最优目标。

PROVED：若各情景完整信息 $Q^*(w)=c$ 相同，则 $R(x)=c-V(x)$，原服务最优面上R恒定；精确M3没有增量。N1有严格风险翻转但唯一M0已经(3,3)，R=0。风险排序变化不是M3收益的充分条件。

P1全部政策为idle、C-only、2A、A+B，Q分别(0,0)、(0,0)、(2,1)、(1,1)，费用分别0、1、1、1。C-only保留未加工kit，但本例没有POST原kit转换活动，故不产生服务；未因其被支配就删除。同比资源hindsight=(2,1)，服务—费用最优面后两项均V=1,C=1，但R=0、1。因此面内筛选确实可有运营含义；这是合成多产出配方见证，不是实际汽车BOM证据，不证明一般新颖性或稳定增益。N3/P2也保留全部预算可行的超需求B库存，按实际需求截断其Q，不因过量库存无利而将其排除。

EXACT_M3=CONDITIONAL。可保留为辅助最优面选择/诊断；不能作为已建立的新主决策方法。NOVEL_DECISION_PROPERTY=NOT_SUPPORTED（独立原创性质）；更广文献边界仍UNKNOWN。
''')
    md('relaxed_m3_mathematical_audit.md',r'''
# 带容忍度M3与三维权衡

保留原 $X_\Omega$ 内所有预算、形成、能力、资格、库容与BTO条件：
$$\min R(x)\quad s.t.\quad x\in X_\Omega,\ V(x)\ge V^*-\delta,\ C(x)\le C^*+\epsilon,\quad\delta,\epsilon\ge0. \tag{M3.05}$$
原 $C(x)\le B$ 一直存在；$C^*+\epsilon>B$ 不扩大原预算。$\delta$ 是车辆/加权服务单位，$\epsilon$ 是同一货币或归一化费用单位；两者都不是任意epsilon加权。$\delta=\epsilon=0$ 时由V*最大及C*面内最小，恰等于精确 $X_{SC}$。只放服务、只放费用、共同放松的域包含关系只保证最小R不增加，不能保证严格降低；这属于KNOWN_RESULT。

P2（N3相同物理实例）完整政策在JSON/CSV中。两产品订单需求3与1；风险1只允许A完整装配，风险2只允许B，PRE单位费用1，总预算3。完整hindsight=(3,1)。原唯一政策(1,1)有V=1,C=2,R=2。

|δ|ε|最小R|示例及正确含义|
|---:|---:|---:|---|
|0|0|2|(1,1)，没有让步|
|1|0|1|(2,0)，V=0,C=2；失去最坏服务保障，不能隐藏|
|0|1|1|(2,1)，V=1,C=3；多付1费用，仍不超预算3|
|1|1|1|可有多个最优成员；不擅自挑有利代表|

独立小例先列完整有限物理域，再对所有整数容忍度变化点列表，并报告所有同R达到者，见 `verification/all_tolerance_breakpoints.csv`。它是合成的全域判别，不是从正式实验结果挑参数。今后管理阈值必须先明确：愿放弃的按期服务绝对量/比例、额外准备授权额度和不可突破底线；来源缺失则实际δ、ε保持NULL。

Pareto定义：最大V、最小C、最小R。若一政策在三维均不劣且至少一维更优，则支配另一政策。本轮全部政策的Pareto成员逐条保存。M3最小R可能返回在V/C上被同R成员支配的代表，故报告整个解集和其中非支配部分；不能宣称每个返回政策都严格Pareto有效。要再筛选必须预先声明额外准则，不在本轮自动加目标。

P3配方同P1，另有共同组件G经一日加工成H，第二日A+H或B+H才能完成订单；H每辆消耗1。G=2时两政策R为0、1；G=1时两者Q都(1,1)，hindsight也降到(1,1)，R都0。齐套瓶颈**消除了严格后悔排序**，并非证明发生严格反转。必须同时重算可行Q*，不能保留旧hindsight来制造遗憾。该反例支持BOM结构影响判别，但属于资源截断直接推论，原创性未证明。

RELAXED_M3=CONDITIONAL：合成例严格非平凡，具条件性服务—费用—后悔取舍；经典ε约束/Pareto方法和两阶段后悔并非新方法。未取得真实参数、管理容忍度或案例效果，不能宣称其优于鲁棒政策。没有开发M3求解器。
''')
    negatives=[];positives=[]
    descriptions={
      'N1_flip_no_M3_change':('风险翻转而M3无改变','(0,2,1)与(2,0,1)的Q次序翻转；M0唯一(1,1,1)，R0'),
      'N2_multiple_same_regret':('多重最优但R相同','2A+B与A+2B均V1,C1,R1；不是有用M3筛选'),
      'N3_unique_M0':('原唯一最优','(1,1)唯一SC最优；精确M3相同'),
      'N4_variable_symmetry':('变量对称运营等价','两条相同标签路线相同库存与Q；M3不创造管理价值'),
      'P1_strict_face_selection':('严格面内筛选','2A与A+B均V1,C1而R0/1；M3只保留2A'),
      'P2_service_cost_concessions':('服务/费用让步','δ1或ε1使R2降1；同时披露V或C代价'),
      'P3_nested_shared_H2':('共享齐套对照','G->H->整车、G2，R0/1'),
      'P3_nested_shared_H1':('共享齐套瓶颈','只改共同组件G1后R0/0，严格排序消失而非严格反转')}
    for cid,(purpose,result) in descriptions.items():
        d=read(OUT/('verification/'+cid+'.json'))
        row=dict(case_id=cid,purpose=purpose,source_nature='EXPERIMENTAL_DESIGN',scope='SYNTHETIC_VERIFICATION_ONLY',all_feasible_policy_count=len(d['all_feasible_policies']),
          complete_policy_table='verification/'+cid+'.json#all_feasible_policies',Q_star=json.dumps(d['Q_star']),
          V_star=d['V_star'],C_star=d['C_star'],M0_face=json.dumps([r['policy'] for r in d['M0_face']],ensure_ascii=False),exact_M3=json.dumps([r['policy'] for r in d['exact_M3']],ensure_ascii=False),
          result=result,independent_verification='verification/independent_recourse_checks.json',novelty_status='KNOWN_RESULT_OR_NOVELTY_UNKNOWN',Gurobi_initializations=0,optimize_calls=0)
        (negatives if cid.startswith('N') else positives).append(row)
    table('m3_counterexamples.csv',negatives);table('m3_positive_examples.csv',positives)
    md('regret_decision_novelty_assessment.md',r'''
# 后悔方法的真实定位

本轮证明的是有界有限域中的存在性、精确M3的筛选充要条件、等hindsight时R=c−V、以及完整物理算例中的差异。它们分别是有限最优性/词典序/标准后悔的性质，不构成新的通用优化理论。具体BOM风险例可用于说明和后续检验，不能凭存在一个正例就宣称可发表原创。

原鲁棒模型优化V；词典序鲁棒模型优化(V,−C)；无服务约束minimax regret优化R，可能牺牲V；精确M3仅在既有SC面中选R；带δ/ε的M3是服务/费用保障下后悔最小化，可描述三维Pareto权衡。六种说法不可互换。

最近似方法的实质约束：Poursoltani–Delage2022 Eq12已给相同hindsight减实际收益的两阶段定义；Table4明确在原最优集合上考察其他准则的最佳表现。本文添加成本最优面不会使这一一般方法自动原创。其连续追索重构也不能不证明地套到整数BTO。Poursoltani等2024的信息基准结果有相对完全追索条件，本BTO并未一般满足。

EXACT_M3=CONDITIONAL（辅助面筛选）；RELAXED_M3=CONDITIONAL（存在严格取舍的参数化研究）；NOVEL_DECISION_PROPERTY=NOT_SUPPORTED；REGRET_METHOD_NOVELTY_STATUS=NOVELTY_UNKNOWN/一般方法贡献不成立。建议将后悔先降为辅助诊断附录，只有证明BOM结构带来的非平凡、未被既有文献覆盖的规律，再申请升级。没有自动实施M3或冻结最终论文路线。
''')
    contributions=[
      ('C1','BTO风险前库存准备模型','APPLICATION_EXTENSION','Q21 Eq1–17/原重构；POM21 Table1','显式有限事件形成与BTO订单资格，不等于确定性模型第一次鲁棒化','只在经认证BTO域适用，真实案例尚未赋值','保留为建模贡献，避免首次声称'),
      ('C2','正常生产与准备资源竞争','NOT_SUPPORTED','POM21 A5；冻结schema PRE资源域','当前PRE专用/净配额，未内生联排正常准备活动','不能将POST正常计划或容量上界称完整PRE竞争','删除当前强贡献表述；仅报告已分配配额约束'),
      ('C3','共享组件灵活性与事前承诺','STRUCTURAL_EXTENSION','COMMON04 §2 Eq1–5、Properties1–6；MA02主文未知','有限风险后转换与形成资格可导致条件性承诺冲突','固定用途着色/互补投入等价需证明；原案例底层共享未观察到','作为路线B候选，通用性价值本身降为已知'),
      ('C4','BOM资源齐套及瓶颈','DIRECT_COROLLARY','DeCroix13主文未知；原T2；POM21 Theorems3–4','整数齐套/可达性可有专门界，但普通守恒不是新割','需独立证明LP加强或服务界严格改善及适用域','与C3/C5机制合并，区分已知界'),
      ('C5','库存形态风险关键性迁移','NOVELTY_UNKNOWN','原T3；DeCroix13未知；POM21风险防护范围','已存精确Q可支持条件性翻转/遮蔽/截断','未建立一般充分条件原创性；不把翻转定义作定理','保留研究候选，扩大主文比较前不称首次'),
      ('C6','服务损失与后悔分离','KNOWN_RESULT','DELAGE22 Eq12/18、PDF21 Table4；DELAGE24 Eq3','D−Q=(D−Q*)+(Q*−Q)是代数分解','服务/后悔排序可不同不构成新定理','降为解释性诊断，合并附录'),
      ('C7','BOM后悔决策方法','NOT_SUPPORTED','DELAGE22 Table4/§7；PROBUST19 Eq32；IFAC22未知','精确M3是词典序面筛选；放松M3是已知ε约束思想','尚无新BOM后悔性质、算法或案例增益','不作核心贡献；允许条件性后续研究')]
    cr=[]
    for cid,name,classification,closest,diff,gap,recommend in contributions:
        cr.append(dict(contribution_id=cid,candidate=name,classification=classification,closest_paper_formula_theorem=closest,
          mathematical_difference=diff,new_mathematical_property='本轮无已证原创通用性质',management_insight='有限准备/残余工序/齐套瓶颈的条件性取舍，不是已校准企业建议',
          evidence_strength='有界BTO历史认证+本轮有限枚举；相关全文缺口保留',missing_proof_or_scope=gap,recommendation=recommend,novelty_gate='NOVELTY_UNKNOWN' if classification in ['STRUCTURAL_EXTENSION','NOVELTY_UNKNOWN','APPLICATION_EXTENSION'] else 'NO_INDEPENDENT_NOVELTY_CLAIM'))
    table('revised_contribution_boundary.csv',cr)
    md('paper_structure_comparison.md',r'''
# 三条论文组织路线

|维度|A：BTO+风险迁移|B：A+用途灵活性|C：B+后悔决策|
|---|---|---|---|
|数学难度|中；需真实Q与迁移条件|较高；共享/承诺配套与资格证明|高；增加完整hindsight、三维权衡与整数评价|
|原创性|条件性，已有库存风险定位强竞争|最有希望的具体耦合，但共享本身已有成熟理论|一般后悔与SC面筛选已知，新增原创证据最弱|
|参数需求|完整物理/费用/风险赋值|另需用途共享与承诺的可信实例|另需管理δ/ε、基准同资源与可行性口径|
|实验需求|配置×风险位置、精确Q、全最优面|加固定用途/灵活用途同资源对照|加原面R全范围、Pareto与放松代价；不能挑坏代表|
|管理含义|有限保护形成及风险暴露迁移|残余加工能力与用途锁定何时值得|可接受牺牲服务/加费用以减少机会损失|
|竞争文献|Q21/POM21/DeCroix/Ford|另有COMMON04/MA02|另有DELAGE22/24、IFAC、p-robust|
|期刊定位|OR/生产与库存应用；不保证可发表|适合结构命题+应用验证的OM/OR路线，需严格证明|需实质新决策性质，否则方法堆砌风险高|
|主要失败风险|仅多机制模型叠加、真实参数缺口|底层共享仅参数化；固定用途基准定义偏差|词典序次级筛选被包装为新理论、后悔牺牲服务被隐藏|

推荐B作为**条件性研究组织**，A是收敛后的可退路线；C不作为本轮主线。现有BTO物理域不含完整PRE正常生产竞争，不能通过标题承诺一个未实现模块。实际案例无底层共享专用总成转换关系时，将独立共享BOM机制实例与真实案例清楚分开，不强行宣称原始企业结构已有该机制。后悔留作辅助评价与附录，待新增结构证据和人工决定后再升级。

推荐不等于最终论文模型冻结、求解授权或发表准入；P0真实案例NO_GO仍在。
''')
    decision={k:p[k] for k in ['P0_PARAMETER_TOTAL','P0_PARAMETER_VALUE_TOTAL','P0_PARAMETER_SOURCE_COMPLETE','P0_PARAMETER_DERIVATION_COMPLETE','P0_PARAMETER_APPLICABILITY_VALID','P0_CRITICAL_BLOCKERS','PARAMETER_EVIDENCE_DISTRIBUTION']}
    decision.update(identity='B1-R-SECOND-ROUND-CLOSURE-20261205',code_baseline=git['HEAD'],branch=git['branch'],scope='FROZEN_BTO_ONLY_NO_MTS',
      ECONOMIC_PARAMETER_STATUS='BLOCK_REAL_CASE_CONDITIONAL_PARAMETRIC',RISK_PARAMETER_STATUS='BLOCK_RESOURCE_LEVEL_CALIBRATION',REAL_CASE_CALIBRATION_STATUS='BLOCK',
      CLOSEST_PAPER_FULLTEXT_REVIEW_COUNT=len(complete),CLOSEST_PAPER_EQUATION_COMPARISON_COUNT=len(comp),comparison_count_definition='14 dimensions/paper, includes explicit UNKNOWN; not count of validated new equations',
      STRONGEST_COMPETING_PAPERS=['DELAGE22_Table4','COMMON04','POM21','DECROIX13_FULLTEXT_UNKNOWN','MA02_FULLTEXT_UNKNOWN','SAWIK21_FULLTEXT_UNKNOWN'],
      RESEARCH_GAP_CLOSURE_STATUS='PARTIAL',EXACT_M3_NONTRIVIALITY='STRICT_FACE_SCREENING_EXISTS_NOT_NEW_PRIMARY_OBJECTIVE',EXACT_M3_STATUS='CONDITIONAL',
      RELAXED_M3_NONTRIVIALITY='STRICT_SYNTHETIC_TRADEOFF_EXISTS_NO_CASE_BENEFIT_CLAIM',RELAXED_M3_STATUS='CONDITIONAL',NOVEL_DECISION_PROPERTY='NOT_SUPPORTED',
      REGRET_METHOD_NOVELTY_STATUS='NOVELTY_UNKNOWN_GENERAL_METHOD_ALREADY_KNOWN',REVISED_CONTRIBUTION_BOUNDARY={r['contribution_id']:r['classification'] for r in cr},
      RECOMMENDED_PAPER_STRUCTURE='B_CONDITIONAL_A_FALLBACK_REGRET_AUXILIARY',P0_PARAMETER_GATE='NO_GO',LITERATURE_GATE='CONDITIONAL_GO',DECISION_THEORY_GATE='CONDITIONAL_GO',
      HISTORICAL_FILES_UNCHANGED=hist['passed'],FROZEN_BTO_CORE_UNCHANGED=True,original_213_protocol_unchanged=True,frozen_35_expectations_unchanged=True,
      NEW_GUROBI_INITIALIZATIONS=0,NEW_OPTIMIZE_CALLS=0,ML_FITS=0,EXECUTION_AUTHORIZED=False,
      OVERALL='CONDITIONAL_GO',overall_scope='仅允许人工审阅后继续独立参数化理论准备；真实案例数值pilot NO_GO，当前未授权任何pilot/模型实施')
    dump('second_round_go_no_go.json',decision)
    md('second_round_report.md',f'''
# B1-R第二轮研究准入审计

本轮身份B1-R-SECOND-ROUND-CLOSURE-20261205。分支 `{git['branch']}`，HEAD `{git['HEAD']}`；未提交工作区快照不是冻结提交。7个既有跟踪修改及大量历史未跟踪成果均单独保留，原状态见 `verification/git_before.json`。仅新增本目录；后续仓库留档由用户另行授权，在独立PR分支处理，不修改研究原件。

## 参数路线：NO_GO（真实案例）
139族全部重审；P0 {p['P0_PARAMETER_TOTAL']}、P1 {139-p['P0_PARAMETER_TOTAL']}。P0的PASS_SOURCE={p['P0_PARAMETER_SOURCE_COMPLETE']}、PASS_DERIVATION={p['P0_PARAMETER_DERIVATION_COMPLETE']}、BLOCK={len(p['P0_CRITICAL_BLOCKERS'])}。172,819原数值单元格逐格可查，但不是172,819个独立估计。55/139仍只代表旧登记本地SHA，校准率NULL。原始结构与部分数量支持物理研究；订单释放、真实准备资源、库容单位、增量成本/预算和资源级风险仍未关闭。不得把合成成本1或外部停产日期当案例校准。

## 文献路线：CONDITIONAL_GO
3篇完成八类证据位置审查；{len(comp)}单元逐维对比含明确UNKNOWN。最强新增竞争定位为DELAGE22 PDF21 Table4的原最优解集合跨准则最佳比较。COMMON04及POM21已经覆盖共享用途价值、库存转化定位及替代互补的一般机制。Ford、C&IE、EJOR、DeCroix、Ma等缺口保留；没有因访问403/404升级创新。

## 决策理论路线：CONDITIONAL_GO
8个登记ID对应7个独立物理定义：N3与P2明确复用同一实例，分别检查唯一原最优和放松权衡。共56条索引政策记录（去除该复用后46条），112项情景值由独立发运程序核验（含复用记录，非112个独立实证样本），均无求解器。完整表同时保留未加工kit及超需求库存的被支配政策；未只列最优候选。三个指定反例和三个正例家族齐备，另含变量对称例。完整hindsight同资源重新选PRE，原budget不随ε放大。精确M3只做SC面筛选：有严格选择见证，也有完全无增量见证。放松M3在合成例有严格服务/费用取舍，不支持新一般后悔方法的原创声称。共享第三物料可消除后悔排序差别，不能误写为严格反转。

## 贡献与研究组织
C1应用扩展；C2“完整正常PRE竞争”不受当前实现支持；C3条件性结构扩展；C4直接推论/机制合并；C5原创性未知；C6一般已知；C7新方法贡献不成立。推荐B路线有条件研究、A备用、后悔辅助；不默认内容最多的C最好。

## 保护、执行及停止
93项上一轮交付哈希、825项执行扩展交付哈希、20,884项历史保护文件全部匹配。包含历史221次结果、35例/213协议和物理核心；没有重复历史数值认证。原B0/U0与全部授权文件未改。新增Gurobi初始化=0，optimize=0，ML fits=0，EXECUTION_AUTHORIZED=false。

综合CONDITIONAL_GO只表示可提交人工审阅并继续明确身份的参数化理论准备；不掩盖P0真实案例NO_GO，也不构成任何有限数值pilot授权。完成后停止研究。用户另行要求的PR留档继续按内容归档，不自动合并。
''')
    # Content hash manifest deliberately excludes itself (no circular self-hash).
    files=[q for q in OUT.rglob('*') if q.is_file() and q.name not in ['sha256_manifest.csv','delivery_index.md']]
    entries=[dict(path=q.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(q.read_bytes()).hexdigest(),bytes=q.stat().st_size) for q in sorted(files)]
    md('delivery_index.md','''# 本轮交付索引\n\n主决策：`second_round_go_no_go.json`；综合说明：`second_round_report.md`。\n\n参数：p0_parameter_priority_register.csv、p0_parameter_source_audit.csv、parameter_value_traceability.csv、economic_parameter_evidence.md、risk_parameter_evidence.md、original_case_data_conflict_resolution.md、p0_parameter_gate_report.md。\n\n文献：closest_papers_fulltext_status.csv、closest_paper_equation_comparison.csv、strongest_competing_papers.md、literature_gap_closure_report.md。\n\n理论：exact_m3_mathematical_audit.md、relaxed_m3_mathematical_audit.md、m3_counterexamples.csv、m3_positive_examples.csv、regret_decision_novelty_assessment.md。\n\n研究决策：revised_contribution_boundary.csv、paper_structure_comparison.md、second_round_go_no_go.json、second_round_report.md。\n\n验证与证据：verification/包含源读取、全政策与容忍度枚举、独立发运枚举、历史保护及Git原状态；evidence/保存原始数值定位和合法来源访问状态。\n\n复核顺序（全部无求解器）：python -B verification/source_audit.py；python -B verification/enumerate_m3.py；python -B verification/recheck_recourse.py；python -B verification/protect_history.py；最后python -B verification/build_reports.py。请从仓库根调用完整相对脚本路径。本目录为审查产物，不是冻结模型/执行授权。sha256_manifest.csv覆盖全部本轮文件（自身除外）；所有旧成果保持原件，不复制冒充本轮求解。\n''')
    q=OUT/'delivery_index.md';entries.append(dict(path=q.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(q.read_bytes()).hexdigest(),bytes=q.stat().st_size))
    table('sha256_manifest.csv',entries)
    print(json.dumps(dict(required_top_level_files=len(list(OUT.glob('*.*'))),manifest_files=len(entries),overall=decision['OVERALL'],P0=decision['P0_PARAMETER_GATE'],literature=decision['LITERATURE_GATE'],theory=decision['DECISION_THEORY_GATE']),ensure_ascii=False))

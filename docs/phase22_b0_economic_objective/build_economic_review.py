"""Write only the independent economic-objective review; never build a model."""
import csv
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
XLSB = ROOT.parent / "2020_dataset_OfAutomotiveProductionNetwork.xlsb"
SRC = "src/prefab_v25/source.py"
FROZEN = "artifacts/v25_phase22_20261110_222857"
IND = "docs/phase22_b0_industry_evidence"
ANL = "https://publications.anl.gov/anlpubs/2022/07/176234.pdf"
NHTSA = "https://static.nhtsa.gov/nhtsa/downloads/CAFE/2023-NPRM-LD-2b3-2027-2035/Argonne-Databases/Documentation/BatPaC%205_2022_Summary%20of%20Updates%20%26%20Changes.pdf"
BMW = "https://www.bmwgroup.com/en/report/2024/downloads/BMW-Group-Report-2024-en.pdf?page=314"
MDPI = "https://www.mdpi.com/2313-0105/10/5/162"


def write(name, content):
    with (OUT / name).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(content.strip() + "\n")


def main():
    baseline = json.loads((OUT / "baseline_identity.json").read_text(encoding="utf-8"))
    ledger = []

    def add(key, name, variable, value, unit, classification, source, locator, meaning,
            role="COST_PARAMETER", year="NULL", price_year="NULL", observed=False,
            derived=False, proxy=False, assumption=False, formula="NULL", url="NULL",
            duplication="Check scope against all other accounts before inclusion"):
        local = Path(source) if Path(source).is_absolute() else ROOT / source
        ledger.append(dict(parameter_id=key, parameter_name=name, corresponding_variable=variable,
            value=value, unit=unit, classification=classification, economic_role=role,
            original_source=source, sheet_or_locator=locator,
            source_sha256=hashlib.sha256(local.read_bytes()).hexdigest() if local.is_file() else "NULL",
            original_url=url, publication_or_dataset_year=year, transaction_price_base_year=price_year,
            scope=meaning, actual_observation=observed, derived=derived, industry_proxy=proxy,
            research_assumption=assumption, derivation_formula=formula,
            double_counting_risk=duplication, can_enter_current_real_economic_budget=False,
            future_admission="Matched currency/year/ownership/incrementality/payment and non-overlap audit required"
                if role == "COST_PARAMETER" else "Not an admitted current-case monetary coefficient",
            code_reference=f"{SRC}:14-23;46-63;98-101; {FROZEN}/direct_diagnostics.py:47-79",
            missing_rule="Literal NULL means unknown; never fill zero or adopt a proxy silently"))

    missing = [
        ("A_a", "Cell/kit新增取得价", "N=sum(u_s)", "currency/kit", "三组件10/6/4一次取得；本案币种、报价、税口径和上游运达包含范围均缺失"),
        ("B_hC", "Cell节点持有增量费", "H_C", "currency/(kit*source_period)", "实际存储/保险/独立融资等须拆分；不是组件采购本金"),
        ("C_kP", "Cell到Pack增量加工费", "P=sum(p_s)", "currency/Pack", "仅新增加工及明确辅料；不得使用完整Pack价值再次加Cell本金"),
        ("D_hT", "T1 Pack持有增量费", "H_T", "currency/(Pack*source_period)", "本案T1库位的真实费用及资本承担主体未知"),
        ("E_kF", "T1到OEM提前运输增量费", "F=sum(f_s)", "currency/Pack", "需匹配路线、载荷、单据及相对正常业务的增量；总运价不自动等于加急溢价"),
        ("F_hO", "OEM Pack持有增量费", "H_O", "currency/(Pack*source_period)", "不得将OEM位置溢价delta当作已测持有费"),
        ("G_hW", "生产在制品实际占资增量费", "H_W", "currency/(Pack_equivalent*source_period)", "在制价值形成时点、权属与实际融资利率未知；WACC不是实际贷款账单"),
        ("H_hU", "上游运输管道实际占资增量费", "H_U", "currency/(kit*source_period)", "20期物理在途不证明采购方承担同长融资"),
        ("H_hV", "T1到OEM管道实际占资增量费", "H_V", "currency/(Pack*source_period)", "取决于付款/权属及运价包含范围，不与节点重复持有"),
        ("I_kUP", "未含于取得价的上游物流费", "N", "currency/kit", "仅在确有独立新增支付且取得价未含时启用；不是自动新增收费项"),
        ("I_kHAND", "独立装卸增量费", "actual_handled_quantity", "currency/physical_unit", "先确认是否含于运费、仓储或加工报价；当前事件单价未知"),
        ("I_kQA", "独立入库检验增量费", "qualified_received_quantity", "currency/Pack", "可用资格A_Q仍需确认；未发现收费数据，不据此擅加检验时长"),
        ("I_kSTORE", "未含于持有费的仓储增量费", "H_n", "currency/(state_unit*source_period)", "与h_C/h_T/h_O择一或明确分项；不得另加同一租金"),
        ("I_kINS", "未含于持有费的保险增量费", "insured_exposure", "currency/(value*time)", "所有权、保额、费率、时间基期均未知"),
        ("I_kRES", "确需支付的专用资源预留费", "contracted_preparation_resource", "currency/contracted_resource", "只在实际合同有此费时启用；不得将物理配额自动货币化"),
        ("B_PRE", "经济准备资金上限", "G_prepare", "same_currency_as_costs", "无本案授权金额/预算期间/现金或承诺边界；旧B=rK不能冒充企业预算"),
        ("O_NORMAL", "正常运营成本基线", "normal_business", "currency/specified_period", "源数据无财务账；不编造完整正常订单调度或默认成本为零"),
        ("O_POST", "风险后追索运营成本", "y_omega", "currency/scenario", "当前正式追索优化按期服务而非费用；不得计入风险前预算"),
    ]
    for key, name, variable, unit, meaning in missing:
        add(key, name, variable, "NULL", unit, "NULL", str(XLSB),
            "All 12 sheets; exact headers in raw_workbook_cost_field_audit.csv", meaning)
    add("ACCOUNT_PAYMENT", "付款/权属/贸易信用/残值口径", "material_lineage", "NULL", "NULL", "NULL",
        str(XLSB), "initial_inventories and initial_flows have quantities only",
        "无采购发票/付款日/所有权转移/融资/残值明细", role="ACCOUNTING_METADATA")
    add("RAW_C_STOCK", "源普通组件期初量", "I_PROD_component", "930|558|372", "component_units",
        "OBSERVED", str(XLSB), "initial_inventories: battery-supplier_prod, source period60",
        "物理观测非价格；等价93个10/6/4 kit；RSP-C排除普通电池库存信用", role="PHYSICAL_REFERENCE", year="2020 filename only", observed=True)
    add("RAW_O_STOCK", "源普通OEM Pack期初量", "I_zp7_Pack", "52", "Pack", "OBSERVED",
        str(XLSB), "initial_inventories: zp7, source period60", "物理观测不证明已付款或可免费用于新增保护库存",
        role="PHYSICAL_REFERENCE", year="2020 filename only", observed=True)
    for key, value, var, unit, formula in [
        ("HU_FACTOR", "20", "H_U", "source_period", "H_U=20*N"),
        ("HW_FACTOR", "1", "H_W", "source_period", "H_W=1*P"),
        ("HV_FACTOR", "1", "H_V", "source_period", "H_V=1*F")]:
        add(key, "固定路径暴露乘数", var, value, unit, "DERIVED", str(XLSB),
            "arcs.process_lead_time_l_ij; Free-timing F09-F11", "仅在全部作业风险前完成、固定提前期和互斥状态口径下成立",
            role="EXPOSURE_FACTOR_NOT_PRICE", derived=True, formula=formula)
    add("LEGACY_C", "旧组件成本归一化计价单位", "x_C", "1", "normalized_value/kit", "SCENARIO_ASSUMPTION",
        f"{FROZEN}/formal_cost_grid.csv", "c_C", "选择计价单位，不是实际采购价1元",
        role="NORMALIZATION", assumption=True)
    add("LEGACY_R", "旧完整Pack/Cell价值比", "x_T", "27/19", "dimensionless", "PROXY",
        "artifacts/v25_phase21_20261110_212532/battery_cost_ratio_evidence.csv", "BATPAC50_EV;108/76;original pp4-5 Figure1b",
        "100kWh EV工程成本模型；不是本案10/6/4组件kit报价；差额包含多个成本项目", year="2022",
        derived=True, proxy=True, formula="108/76=27/19", url=NHTSA)
    add("LEGACY_RANGE", "跨设计完整价值比包络", "r", "13/10|157/100", "dimensionless", "PROXY",
        "artifacts/v25_phase21_20261110_212532/battery_cost_ratio_evidence.csv", "BatPaC4;Figure5 row20",
        "不同电池设计的1.30-1.57，不是本企业置信区间或增量加工费区间", year="2020", proxy=True)
    add("LEGACY_DELTA", "旧OEM位置溢价", "x_O", "0|1/20|1/10|1/5", "fraction_of_T1_value", "SCENARIO_ASSUMPTION",
        f"{FROZEN}/formal_cost_grid.csv", "delta_O", "事前压力/敏感性设计，不是运费或实测年持有率", assumption=True)
    for k, val in [(215, "5805/19"), (644, "17388/19"), (1073, "28971/19")]:
        add(f"LEGACY_B_{k}", "旧需求规模代理预算", "c_C*C+c_T*T+c_O*O", val, "normalized_value",
            "DERIVED", f"{FROZEN}/formal_budget_grid.csv", f"K={k};B_baseline",
            "K来自需求尺度，货币含义仍依赖代理；不是可用资金观测", role="PROXY_BUDGET_NOT_CASH",
            derived=True, proxy=True, formula=f"B=(27/19)*{k}")
    add("REF_LABOR", "BatPaC直接装配人工分项", "P_not_adopted", "16", "model_USD/Pack", "PROXY",
        f"{IND}/buffer_cost_evidence.csv", "E12/S04;Tables9.4/9.6;printed pp106-107",
        "仅工程模型直接人工分项，不含完整增量加工；非本案成本下界", year="2022", derived=True,
        proxy=True, formula="(170000+150000)/500000*25", url=ANL)
    add("REF_FREIGHT", "第二生命周期电池运输代理", "F_not_adopted", "200", "USD/Pack", "PROXY",
        f"{IND}/buffer_cost_evidence.csv", "E17/S10;transportation section", "1000km/90%payload含危险品及包装假定；非当前T1-OEM路线的提前运输增量",
        year="2024", proxy=True, url=MDPI)
    add("REF_WACC", "BMW集团税前WACC", "opportunity_capital_not_paid_fee", "12%", "1/year", "PROXY",
        f"{IND}/buffer_cost_evidence.csv", "E18/S12;printed p53", "集团管理机会资本率；不能直接当本案T1融资/仓储费", year="2024", proxy=True, url=BMW)
    add("REF_HOLD3", "其他企业模型持有输入", "h_not_adopted", "3%", "1/model_period_unknown_calendar", "PROXY",
        f"{IND}/buffer_cost_evidence.csv", "E19/S11", "2025online/2026卷期研究的其他企业估计；不可换成年/日费率",
        year="2025online;2026issue", proxy=True, url="https://www.tandfonline.com/doi/pdf/10.1080/01605682.2025.2497855")
    add("REF_WC15", "BatPaC营运资本比例", "working_capital_stock", "15%", "capital/annual_variable_cost", "PROXY",
        f"{IND}/buffer_cost_evidence.csv", "E21/S04;section9.5.1 Table9.9;printed p117",
        "资本存量/年度可变费用比；不是年持有利率", year="2022", proxy=True, url=ANL)
    with (OUT / "economic_cost_ledger.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(ledger[0]))
        writer.writeheader()
        writer.writerows(ledger)

    documents = {
"cost_accounting_and_double_counting.md": r"""
# B0成本归属、物料状态与重复计量审查

本案完整真实费用不可识别。下列账户是**待审定的数学定义**，不是已启用模型，也没有将任何NULL改成零。物理库存、取得资金、期间费用、机会资本与风险后费用必须分账。

## 1. 原始数据与计量单位

原XLSB SHA256为`1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e`；本轮实际读取12表及全部列，见`raw_workbook_cost_field_audit.csv`。`initial_inventory_I_np0/safety_stock/max_inventory`是数量；`planned_flow/capacity_c_ijt`是流量或界；`transportation_size_s`在本工作簿全为0且没有货币语义。不能把它们用作单价。`operations`的alpha全0；beta用于编译工艺资格而非成本，见`src/prefab_v25/source.py:98-101`。不存在把未知费用认作免费运营的依据。

Cell在本模型指10/6/4三组件配齐kit，不是一颗电芯。BOM一kit转成一Pack；单位数量关系不提供kWh或美元价值。已有普通组件930/558/372和OEM Pack52是实物量；单据、所有权、付款与账面金额缺失，不能仅凭库存记录就断言全部已支付、可作免费新增保护库存。冻结RSP-C不计入普通电池库存/历史流信用，本轮保持不变。

## 2. 推荐的预算账户边界

研究问题适合“新增保护准备的支出/承诺额度”：对同一主体、币种、价格基期、税口径、准备窗口定义

\[
G_{commit}(w)=aN+k_PP+k_FF+\sum_n h^{paid}_nH_n+K_{extra}^{paid}(w).
\]

N=Σu、P=Σp、F=Σf；a为取得一kit全部材料的本金/采购支出，只计一次；kP是新增加工及经审定辅料，kF是保护作业相对基准需要承担的运输费，h_paid是未被其他报价包含的实际增量仓储、保险或融资等单位期间费用。每个分项必须确认“是否产生、谁承担、何时承诺、包含范围”。K_extra仅在确有非重叠收费证据时启用；不存在单据不等于该费为0，亦不强行补所有潜在费用。

采购本金是占用/承诺的资产资金，不等于该库存价值已全部作为经济损失消耗。未设置残值、消耗收益及后续回款，不能把G_commit称为全生命周期净利润损失。若企业实际考核现金峰值或营运资本存量，必须另有付款日期、信用期、应付账款、风险前现金流台账；一个Σ支出约束不自动等于现金流或峰值流动性约束。当前这些数据全部NULL。

机会资本账户应另记`G_opp=Σρ_n V_n Δt`。WACC可用于有说明的规范性资本评价，但并非实际借款利息或已支付费用。若企业明确采用包含机会资本的“综合经济资源额度”，可以重新审定该预算定义；不得把它混称现金上限。当前目标推荐只在上述G_commit账户审定后成立，不把WACC直接塞进真实支出预算。

## 3. 成本—状态对应

|物料状态/转换|数量及暴露|资金/费用归属|防重复规则|
|---|---|---|---|
|上游取得并运输U|N，H_U=20N|取得aN一次；是否付上游运费/融资待核|到达C不再购入同一批材料；到岸价含运费则不另加|
|PROD未加工组件C|C_s，H_C|材料价值转入此状态；仅新增期间费用|实物组件h_i按10/6/4折算或kit费率二选一|
|投产、在制W|P，H_W=P|本金从C转W；新增加工kP；如确实承担才计融资|C在投产时扣除；不能同时按完整Pack价和Cell本金收费|
|完成Pack、T1节点T|T_s，H_T|转入材料+增量加工的资产价值；期间费另核|完工才计T；W不再同时占同一批货|
|发运、管道V|F，H_V=F|运输费kF一次；在途占资依权属/付款|已发运从T扣除，未到达不得计O；运费含保险/融资须剔重|
|OEM合格可用O|O_s，H_O|只在到达且A_Q合格后形成；此时不再购入本金|待检不等于可用；不擅设正检验期或最低驻留|
|τ后追索yω|原BOM生产、运输、按期交付|如研究其费用需另建情景费用账户|不得用ω后费用消耗风险前G_commit预算|

在固定路径、零期前消费/报废、所有作业≤0⁻完成的既有设计前提下，N=C0+T0+O0，P=T0+O0，F=O0。物理状态互斥时间分割不代表所有费用同一主体承担；固定费用、税费、保险与持有也不能因状态互斥就自动认为互不重复。

## 4. 旧口径的代数桥与限制

旧冻结`cC=1,cT=r,cO=r(1+δ),B=rK`是归一化端点价值预算。只有形式上取a=1、kP=r−1、kF=rδ且不含其他费用时，才有

\[
aN+k_PP+k_FF=C_0+rT_0+r(1+\delta)O_0.
\]

这是恒等式，不是实测分解。完整Pack/Cell价值差可能包括辅料、利润、间接费、保修等；不能断言差额全部是加工。δ不是经过路线计价的运输费。将旧cT T+cO O再与aN相加会重复材料本金；将δ和已含于δ的运费/持有再加一次也会重计。

在P2中h_n须由价格账户映射，不能只凭物理H就收费。固定20/1/1下，管道费用可并成(a+20hU)N+(kP+hW)P+(kF+hV)F；仅观察合计不能分别识别这些共线费率。状态价值随加工资本化时点变化，不能默认在制全程按成品总价计息。

## 5. 基础业务与增量保护

若正常业务是所有可比方案共同的固定成本，才可在比较中消去；有挤占、替代采购、后移运输或加班时，必须先确定正常业务基线才能识别增量。当前不存在正常准备期调度/成本台账，不假定其为零，不扩展为完整生产排程。专用C_pre/F_pre是物理研究参数，不是已测企业剩余资源，更不是货币成本。
""",
"economic_objective_comparison.md": r"""
# 三种经济目标的正式比较

**当前启用选择：BLOCK。条件性目标设计推荐A；C只可作为独立物理机制对照，不能替代“有限经济准备预算”的主问题。**

设w为场景无关的完整风险前自由定时流账，x=φ(w)=(C0,T0,O0)。\(Q_\omega(x)=\max_{y\in Y(x,\omega)}\sum_{g,t\le d_g}y_{gt}\)，\(v(w)=\min_{\omega\in\Omega}Q_\omega(\phi(w))\)。Y为原完整整数BOM、库存、提前期、交期及L1/L2/L3约束；不可追索w排除，不伪造Q=0。Ω必须事前指定冻结子集及哈希，不自动池化55个档案标签。所有方案共享同一准备资格、物料/供应/仓位边界与风险后模型。

|维度|A：预算下最大最坏服务|B：服务门槛下最小准备费|C：物理配额下最大最坏服务|
|---|---|---|---|
|数学定义|max v(w)，G(w)≤B，w∈W| min G(w)，Qω(φ(w))≥S_min ∀ω，w∈W|max v(w)，P≤C_pre，F≤F_pre，w∈W|
|数据完整性|G、B和准备资源/资格未齐，当前BLOCK|同缺口，另缺独立S_min，当前BLOCK|配额/供应/资格数值未冻结；完整实例BLOCK|
|经济含义|明确的资金—最坏服务前沿，符合问题|实现既定SLA的最低资金；改变主问题|专用资源—服务机制，不是货币预算|
|管理解释|给定额度配置形态/位置|给定承诺服务申请资金|给定资源划拨配置，不能宣称预算效益|
|多重最优|服务平台上可能多种支出/位置|同最低费用仍有多位置|最优服务不能识别任何经济最便宜配置|
|参数敏感性|B及各不重叠费率、资源|S_min及同样费率、资源|C/F/上游供应/窗口，费用不参与|
|规模|既有O(W)准备流账+1个费用约束|同规模；服务下限逐情景保证|可少一个货币约束；仍需完整物理边界|
|C&CG|最大化：限制情景MP给UB|最小化：限制情景MP给LB|与A服务层同向，不等于接口可复用|
|研究问题匹配|最高；但不能称现有成本已真实校准|适合作为预算前沿反函数/补充|仅物理识别/边界对照，不能悄悄替代主线|
|发表质疑|代理预算冒充企业金额；双计费用；预算/价格联动|S_min事后选取；商业SLA无来源|资源指标被命名经济预算；无代价C缓冲支配或非唯一|

W需包含零跨τ管道、A_Q可用资格、共同u/p/f和必要准备物理边界。C_pre、F_pre仅限制P/F，对未加工C不产生直接限制；C仍需有效供应/上游/库存边界。不能据此断言真实完整模型一定无界（原库存界可能限制C），也不能把未审供应量默认为无限并称C完整。C不需要货币成本即可形成严格声明的参数化物理模型，但**本任务研究问题的经济预算解释不能由C提供**。

“所有成本均分项实测”不是唯一准入办法：覆盖相同完整作业且不重复的匹配总报价也可构成G，只是无法分别识别加工/持有敏感性。当前没有这种本案报价。行业代理能支持有条件的假设性成本研究，必须另冻结参数域和经济解释；本轮不填入数值，不启动模型。

推荐路径：保留A为条件性主目标；先冻结支出/承诺账户与最小数值实例，再用B绘制相同账户的服务资金前沿；C用于同物理域的机制与资源对照。无法取得真实企业成本时，A可作为明确标注的参数化经济研究，而不能声称现有数据已支持真实企业预算。
""",
"economic_budget_identifiability.md": r"""
# 经济预算可识别性与原始证据审查

**ECONOMIC_BUDGET_VALIDITY=BLOCK_REAL_CASE_BUDGET。** 12张原表无显式价格/费用/币种字段，已独立读字段和数值；没有将前序报告代替本次原数据核验。alpha/beta不是识别出的财务参数；原始文件名2020不能作为交易价格年份。

## 1. 六项直接回答

|问题|本次结果|
|---|---|
|有完整C_prepare吗？|无。取得a、增量加工kP、路线运输kF、真实节点/管道费及包含范围均NULL。|
|不同形态能同货币计价吗？|数学上可，当前缺匹配币种、价格基期、税/报价范围及kit能量映射，不能直接把USD/kWh与本案kit相加。|
|采购与占资可区分吗？|概念上可；本案产权、付款日、资本化时点、信用和融资未观测，数值不能分解。|
|可计算位置增量吗？|物理P/F/暴露差可推导，但本案差额金额无法填出。没有将位置溢价δ称为实测持有/运价。|
|预算B现实可用吗？|无本案资金授权/准备期财务记录；旧B=rK只给代理价值额度，不是企业现金或净费用。|
|能给成本上下界吗？|在确认费用非负的规范性模型中仅有0这一平凡下界，无本案有限上界；外部16美元人工、200美元运费、12%WACC均不是本案上下界。|

## 2. 代理来源核对及使用边界

|原证据|原始定位与当前处理|
|---|---|
|BatPaC5 108/76=27/19|[官方摘要](https://static.nhtsa.gov/nhtsa/downloads/CAFE/2023-NPRM-LD-2b3-2027-2035/Argonne-Databases/Documentation/BatPaC%205_2022_Summary%20of%20Updates%20%26%20Changes.pdf)，pp4–5 Figure1b；归档原行已重验精确比值，只作工程价值代理。|
|1.30–1.57|旧`battery_cost_ratio_evidence.csv`中的BatPaC4 Figure5 row20跨设计包络，不是本案费用区间。|
|装配人工分项|[Argonne手册](https://publications.anl.gov/anlpubs/2022/07/176234.pdf)，printed pp106–107 Tables9.4/9.6；本轮原网页再次核实。仅是工程模型分项，不能确定完整本案增量加工。|
|第二生命周期运输200美元/Pack|[原论文](https://www.mdpi.com/2313-0105/10/5/162)；既有E17/S10登记的路线/载荷/包装范围不同；本轮网页超时，未宣称重新核实全文，也未采用其价格。|
|BMW集团12% WACC|[2024原报告](https://www.bmwgroup.com/en/report/2024/downloads/BMW-Group-Report-2024-en.pdf?page=314)，既有E18/S12定位printed p53；本轮网页因体积限制未重取，保留既有证据状态。集团机会资本率不是本案付息费率。|
|其他模型3%/期|既有E19/S11原[论文链接](https://www.tandfonline.com/doi/pdf/10.1080/01605682.2025.2497855)；周期未与源期匹配，禁止换成年/日。|
|15%营运资本比例|同Argonne手册§9.5.1/Table9.9，printed p117，本轮原网页核实其为营运资本相对年度可变费用的比例，不是年持有率。|

其余通用carrying百分比或工资敏感性不能填补本案价格。详细可追溯记录见台账`original_source/sheet_or_locator/original_url/source_sha256`以及既有`source_registry.json`；本轮未下载新数据、未新增财务校准。文献出版年不自动成为价格基期。不能将不同来源USD、2023USD、未知模型期间的百分比和无币种kit值直接合并。

## 3. 部分费用和条件性界

只有在已核实账户不重复、同币种且所有遗漏项非负时，已知分项和才是总费用下界。当前没有匹配本案例的正金额分项；不能把外部成本分项当成严格正下界，也不能把NULL当0得到“真实费用”。没有可靠本案上界，无法证明计划可负担。

若未来能够审定同账户逐计划界\(G_L(w)\le G(w)\le G_U(w)\)，且B和物理域相同，则G_U≤B证明可负担，G_L>B证明不可负担，中间情形未知。A的低费用放松给服务上界，高费用保守域给服务下界；不能在没有已知B时给该不等式套数值。存在补贴、返利、残值或净负费用时先重审非负遗漏假设。

## 4. 归一化没有产生新证据

在a>0、同一完整支出账户下，可定义rP=kP/a、rF=kF/a、rh=h/a（1/源期），β=B/(aD)，D=3003。a=1仅改变计量单位；若真实a、B都未知，β仍是研究参数，不是观测预算。WACC与现金混账或价值存量/期间流量不一致时，归一化不能补救。

旧`formal_budget_grid.csv`的K=215/644/1073由平均日需求3003/14及1/3/5期尺度取整，B_baseline=5805/19、17388/19、28971/19。`direct_diagnostics.py:54`实际按每次rK建立预算；改变r而固定K同时改变额度。以后纯加工价格敏感性应固定同口径B，或明确称为固定T1购买力研究，不能归因于单一价格变化。本轮未改旧配置。
""",
"lexicographic_objective_review.md": r"""
# 服务优先词典序目标审查

**数学上CONDITIONAL；费用层目前BLOCK；原正式Direct没有实现两个求解目标。**

## 1. 原代码事实

冻结`artifacts/v25_phase22_20261110_222857/direct_diagnostics.py:36-79`只有`setObjective(z,GRB.MAXIMIZE)`，没有`setObjectiveN`、最小费用目标或显式两次词典序求解。预算是约束。`design.py:162-182`解析覆盖在服务可行性内部取最低费用见证；这是数学证书/代表选择，不能写成Direct已求解多目标。

原`model_constraint_audit`及`unresolved_model_issues.csv:I01`的代表冲突仍开放：δ=0、L1_S1_LONG_ABRUPT/K1旧归档(304,1,0)与升序lex更小(304,0,1)同Q/同费，代码采用minO后argmin C而非文档升序lex(C,T,O)。本轮仅静态确认选择逻辑，未调用exact_cover或重新验证旧服务值；旧见证不作为新B0最优结果。不得以本报告声称已修复实现。

## 2. 推荐但未启用的两层定义

在完整物理域和同一审定账户G、预算B、冻结Ω下，第一层
\[
V^*=\max_{w\in\mathcal W,G(w)\le B}v(w).
\]
令\(\mathcal R_0^w=\{w\in\mathcal W:G(w)\le B,\ Q_\omega(\phi(w))\ge V^*\ \forall\omega\}\)。第二层
\[
G^*=\min_{w\in\mathcal R_0^w}G(w),\qquad
\mathcal R_1^w=\{w\in\mathcal R_0^w:G(w)=G^*\}.
\]

它不改变第一层最坏按期服务含义，不与预算冲突（R1⊆R0），可排除同服务下更高支出方案。预算可能有结余；并不要求全部花完。第二层必须与预算同账户，不能一层使用取得资本、另一层不经说明改为包含WACC的生命周期成本。

不得用ε加权和代替层级认证；不能只靠优先级参数名称就声称严格词典序，未来实现应固定已认证V*、明确服务整数量纲/容差、重新证明费用层全局界。尚未精确认证第一层或第二层时，输出PARTIAL，不能借用主服务gap证明全部层完成。当前没有作任何数值求解。

## 3. 多重最优及展示

R0^x=φ(R0^w)、R1^x=φ(R1^w)分别报告各位置min/max、投影政策数、位置替代与服务/费用相同的经济等价。时间排程不同但端点相同不得算成多个政策；全集计数必须有穷尽证据，否则只报上下界/PARTIAL。升序lex(C,T,O)可仅作R2展示，不是位置优势。即使费用层唯一形成费，也可能多个端点或多个合法JIT时序。

对固定物理域和费用，定义C_req(v)=min{G(w):∀ω Qω≥v}，不可行v记∞，则V(B)=max{整数v∈[0,3003]:C_req(v)≤B}。这给A/B共同前沿；C_req非降，整数服务通常有台阶，不假设连续、凸或普遍存在影子价格。若相同服务平台V*不变，第二层费用C_req(V*)也不随该平台内B改变。预算闲置可来自物理瓶颈、需求饱和或整数台阶，不构成预算无效的充分证据。

单靠不同h_T/h_O不证明位置优势。Q总配额自由集中时各端点存在节点零暴露JIT见证，节点持有费不能制造必须持有的差异；管道费仍可形成有效系数。QR等额外有限速率如果另获批准则可能产生真实物理等待，但不能为获得配置切换暗加速率或日历。本轮未激活QR、未设最低持有时间。
""",
"economic_sensitivity_design.md": r"""
# 条件性经济敏感性设计（未运行）

当前没有可执行真实经济实例。下表区分已有结构依据、尚需冻结的研究参数和无法进行的实证推断；所有数值结果均NOT_COMPUTED。先定义账户与物理域，再事前冻结轴/区域，不依观察到的排序或位置切换选择参数。

|问题/实验|保持不变|允许变化及来源|当前准入|
|---|---|---|---|
|预算—最坏服务前沿|同G、Ω、资源、A_Q|B或β；实际金额NULL|只能设计；须先审定成本/额度；不能给企业数值结论|
|Cell/T1/OEM配置|同B/G/风险目录/合格接口|位置支持消融；完整R0/R1投影|已有BOM/路径可作静态可行性分析；服务新结果未计算|
|风险位置交互|完全相同准备/费用|冻结L1/L2/L3身份分别报告，明确子集|不改风险、不根据Q筛选；不自动池化|
|准备窗口|同资源总量/费用|结构临界W<20、20、21、≥22|可做结构推导；W不是企业实际准备期，QR时数量相关临界另审|
|增量加工|固定B而非固定rK|rP非负符号域；可靠行业数值区间NULL|条件性阈值设计，不以r−1实测代入|
|提前运输|固定B、取得费、路径/权属|rF及可追溯运输分项|条件性，200美元不是本路线基准|
|节点持有|同资源Q或独立批准QR|hC/hT/hO；同单位/期|Q下零节点暴露是合法边界；不人为强制最低驻留|
|管道占资|同所有权/付款范围|hU/hW/hV，或明确机会资本账户|实际费率NULL；固定提前期共线性，不能伪称独立估计|
|预算与物理配额对照|同BOM/网络/窗口/风险|独立改变C_pre/F_pre/S_pre等|配额数值仍需冻结；不把Pack配额当货币预算|
|真实企业成本效益/现金ROI|要求真实资金及业务反事实|本案金额、支付和回款|BLOCK，无完整台账，不能用代理完成|

给定两个同服务且物理可行计划w,w′，费用交点满足
\[
a\Delta N+k_P\Delta P+k_F\Delta F+\sum_nh_n\Delta H_n+\Delta K_{extra}=0.
\]
这是候选临界超平面，不证明两计划在全局最优费用下包络上，更不证明必然发生位置切换。Δ相关量全零时该轴不可识别；交点不在可接受域时不能报切换；有重叠最优投影时应称替代/并存。仅形成时间改变而φ不变不能报缓冲位置切换。服务台阶还需核验C_req(v)=B。

预算单调检验：固定其他参数，扩大B不降低V；增加非负费用不扩大可负担域；增大已审物理资源不缩小物理域。实测费用缺失不等于0，零费仅可作为明确机制边界对照。跨币种/年份先统一报价范围和真实换算证据，未知源期日长时不将年率机械乘20/365。

最终每个参数身份报告V*、G*、R0/R1各位置界、等价政策、活动约束、预算松弛、不可行/未认证状态。不可行点不删，不用单个求解器返回点宣称形态或位置优势；不得因代理设定产生翻转就写成真实企业推荐。本轮没有选取新数值网格或运行实验。
""",
"ccg_economic_objective_review.md": r"""
# 经济目标对C&CG的影响（数学审查）

冻结Phase2.2实际是Direct全情景块与解析覆盖，不能把其他版本C&CG称为现成正式接口。以下均为条件性结构，不是新算法实现或收敛实测。

## 1. 共同结构

Master加入共同u/p/f、时间库存/暴露、专用资源、已审费用账户及按方案的预算/服务约束；无ω下标，维持两阶段非预见性。确定性准备期间数量增加不代表多阶段信息。零跨τ管道、A_Q资格和原L1隔离放行成立时，Oracle仍以x=φ(w)为输入、对完整整数追索最大化按期服务，最外层找最小Q风险。准备费用不进入追索服务目标，也不将Oracle改成风险后最小费用。

若未完成在制/在途、待检库存跨τ，或权属改变可用物料，三维接口未必充分；本轮不扩展该状态。风险后保留所有BOM、原库存界、提前期、订单及冻结L1/L2/L3，不偷换其他版本。

## 2. A/B/C及上下界方向

|方案/层|限制情景Master|分离/Oracle|全问题认证方向|
|---|---|---|---|
|A主服务|max Z；w∈W，G≤B；已含ω块，Z≤S(yω)|查所有ω可行性及最小Q|MP全局上界给UB；全目录可服务计划给LB|
|B资金|min G；所有已含ω要求S(yω)≥S_min|查不可追索或Q<S_min风险|MP全局下界给LB；完整可服务计划费用给UB|
|C主服务|max Z；物理配额/供应等，不冒充钱|与A相同|与A相同；有界性不能依不存在的经济预算证明|
|A第二层|min G；G≤B，服务≥已认证V*|与B同构|另行费用LB/UB认证；不借主层gap|

对违反风险添加完整追索变量和约束块。固定x下的常数Q(xk,ω)不能写成对所有x有效的常数最优性割。不可追索加入完整物理块可排除该w；不伪造Q=0、不静默删政策。若费用含固定启用/非线性分段条款须另审线性化/界，目前不擅自实现。

## 3. 对偶、旧割和精确收敛

原追索有整数服务/流和floor累计释放，不能一般LP强对偶化；LP服务值是IP服务上界，不是精确认证。整数不可行也不必有LP Farkas射线。完整块生成不依赖经典连续Benders割；如要对偶化/逻辑割，需要新证明。

仅当同网络、目标、风险、有效端点域包含关系已证明时，旧服务不等式才可代入φ(w)。费用变动可能不改变固定政策Q，但新准备域可能超旧预算证书范围、触及原库存界；不能直接复用旧解析别名、最优值或费用缓存。所有缓存绑定模型/风险/费用/资源/目标层身份。

有限Ω、正确完整块、每层Master及分离全局认证、适当有界/最优可达条件下，未闭合时加入尚未包含的真实违反风险，最多补入|Ω\S0|个块后成为完整展开。已含风险再次违反意味着接口/数值/认证问题。A/B可用正取得费及有限预算（或已知可行成本上界）辅助有界性；C需独立物理界，不宣称没有资金约束便自动有界。未认证、缺失或不可行状态必须保留。

费用暴露为第一阶段确定性线性表达式本身不要求重做风险后对偶；但新的可行域、接口和目标层认证都须审查。后续需独立PreparationSpec、物料残差/资格、端点导出、同Phase2.2完整追索适配、分层界与集合报告。当前CCG_REUSABILITY=CONDITIONAL_STRUCTURE_ONLY_NEW_INTERFACE_REQUIRED；未授权修改或执行。
""",
"final_economic_objective_decision.md": r"""
# Phase 2.2 B0 Economic Objective Final Selection

日期：2026-12-01。**最终启用选择为BLOCK；条件性目标设计明确选A：经济准备额度内最大化最坏按期服务，第二层在已认证最优服务集合内最小化同一准备支出。** 这不是当前模型实施GO。B是补充服务—资金前沿，C是物理机制对照，二者不能填补A的真实经济数据缺口。

## 1. 基线与本轮独立证据

分支`v2.5-phase1-numerical-certification`，HEAD `02143f46cab6e6a173a0f495e21b20d21311096f`；冻结包`artifacts/v25_phase22_20261110_222857`。正式档案未跟踪，身份以哈希链为准，不能只报HEAD。本轮核验915冻结条目、4份上游清单、5份登记代码，保护1651份既有输入；读取指定五目录75份文本，直接重新读取XLSB全部12表及字段、BOM与网络，不以旧报告代替原数据。

源SHA256 `1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e`。12节点11弧、87059条BOM，BEV3003辆/28组。C为PROD配齐组件kit，T为T1完成Pack，O为OEM合格Pack；10/6/4→1Pack，路径20/1/1源期，τ=0，风险后14源期。20/21/22是路径临界，不是实际企业准备窗口。零跨τ管道、资格A_Q、资源Q/QR的适用前提与此前规格完全保留，未加日历或最低驻留。

原始数据没有财务列或货币单位；ops.alpha全0不代表免费加工，beta是工艺资格；已有普通库存只含实物量。冻结归一化r=27/19等来自工程代理，δ是研究情景。完整原字段、实物量、代码AST与比值/预算算术见本目录`raw_workbook_cost_field_audit.csv`、`raw_economic_source_checks.json`。外部原链接访问情况及局限见`economic_budget_identifiability.md`。

## 2. 必须作出的目标选择

|方案|当前正式启用|原因/角色|
|---|---|---|
|A|BLOCK|最匹配论文有限资金主问题，但完整G、真实B及数值准备域未齐；条件性首选设计|
|B|BLOCK|同样成本缺口且无事前业务S_min；可在同账户下作A的前沿补充|
|C|BLOCK_AS_PRIMARY; CONDITIONAL_PHYSICAL_BENCHMARK|不需要钱便能定义物理机制，但当前资源/资格实例未冻结，且不能声称回答有限经济预算主问题|

因此不勉强宣称任一方案当前具备真实企业经济实例。**后续选择A的条件性参数化研究是允许提出的路线，而不是将本次BLOCK改写成GO。** 无真实企业费用时必须标注规范性/情景支出参数；不能称企业现金最优、财务ROI或实证最优位置。没有行业日历不构成数学失败，合法JIT继续保留。

## 3. 推荐经济账户与目标

主目标：\(\max_w\min_{\omega\in\Omega}Q_\omega(\phi(w))\)，约束为同一审定的\(G_{commit}(w)\le B_{pre}\)以及完整准备物理域。G_commit一次计入取得本金、增量加工/运输及实际承担且未重复的期间费用；不自动计入WACC机会资本，不将风险后费用混入事前预算。该账户是资金支出/承诺，不等于净经济损失、利润或峰值现金。

次目标：固定已精确认证V*，最小化同一G_commit。不改服务定义、不采用ε，不要求花光预算；保留R0/R1全部端点范围/经济等价，lex仅展示。原Direct仅max Z，费用代表的文档/代码冲突I01仍待独立解决；本轮未修正式代码。

## 4. 最终状态

|字段|判定|
|---|---|
|ECONOMIC_COST_DATA_COMPLETENESS|BLOCK_CURRENT_CASE_MONETARY_DATA|
|PREPARATION_COST_IDENTIFIABILITY|BLOCK_VALUES_AND_ACCOUNT_SCOPE|
|HOLDING_COST_IDENTIFIABILITY|BLOCK_CURRENT_CASE_RATES|
|PIPELINE_COST_IDENTIFIABILITY|BLOCK_FINANCIAL_VALUES; CONDITIONAL_PHYSICAL_EXPOSURE|
|DOUBLE_COUNTING_RISK|CONDITIONAL_ACCOUNTING_RULES_DEFINED_NOT_INSTANCE_CLEARED|
|ECONOMIC_BUDGET_VALIDITY|BLOCK_REAL_CASE_BUDGET|
|OBJECTIVE_A_FEASIBILITY|CONDITIONAL_SYMBOLIC; BLOCK_CURRENT_INSTANCE|
|OBJECTIVE_B_FEASIBILITY|CONDITIONAL_SYMBOLIC; BLOCK_COST_AND_EXOGENOUS_S_MIN|
|OBJECTIVE_C_FEASIBILITY|CONDITIONAL_PHYSICAL_ONLY; BLOCK_AS_ECONOMIC_PRIMARY|
|LEXICOGRAPHIC_OBJECTIVE_VALIDITY|CONDITIONAL_MATHEMATICAL; BLOCK_COST_LAYER_EXECUTION|
|RECOMMENDED_PRIMARY_OBJECTIVE|A_DESIGN_ONLY_NOT_ACTIVATED|
|RECOMMENDED_SECONDARY_OBJECTIVE|MIN_SAME_PREPARATION_EXPENDITURE_AT_CERTIFIED_SERVICE|
|ECONOMIC_INTERPRETATION_SCOPE|CONDITIONAL_PARAMETRIC; NO_REAL_ENTERPRISE_BUDGET_CLAIM|
|CCG_REUSABILITY|CONDITIONAL_STRUCTURE_ONLY_NEW_INTERFACE_REQUIRED|
|MODEL_IMPLEMENTATION_READINESS|BLOCK|
|SOLVER_EXECUTION_AUTHORIZED|FALSE|

## 5. 阻塞项与可保持内容

必须先审定：①主体/币种/价格基期/税、取得/支付/机会资本边界；②a与完整增量加工、运输、期间费用或可替代的非重叠匹配总报价；③有现实含义B或明确非实证参数域；④W、专用供应/生产/运输、准备仓位与A_Q的数值实例资格；⑤R0/R1集合、旧I01代表冲突和新接口有效域。不是每种潜在费都必须有独立单价，但必须证明已含/不适用，不能用NULL=0补全。

保持不变：冻结网络/BOM、L1预置组件累计放行语义、L2/L3容量、风险轨迹/子集身份、无Γ重定义、完整整数追索、自由源期时间、合法JIT、原正式C&CG及所有既有数据/结果。本轮只新增此审计目录；无Gurobi环境或模型调用、optimize=0、ML fits=0、正式实验=0，不创建或合并PR。

验证证据见`review_validation.json`与`solver_free_test_results.txt`；输入保全见`protected_input_sha256.csv`与最终`sha256_manifest.csv`。静态测试通过仅证明本审计内部一致及保护边界，不代表模型或经济数据验收通过。完成后停止，等待人工审阅。
""",
    }
    for name, content in documents.items():
        write(name, content)
    statuses = {
        "ECONOMIC_COST_DATA_COMPLETENESS": "BLOCK_CURRENT_CASE_MONETARY_DATA",
        "PREPARATION_COST_IDENTIFIABILITY": "BLOCK_VALUES_AND_ACCOUNT_SCOPE",
        "HOLDING_COST_IDENTIFIABILITY": "BLOCK_CURRENT_CASE_RATES",
        "PIPELINE_COST_IDENTIFIABILITY": "BLOCK_FINANCIAL_VALUES; CONDITIONAL_PHYSICAL_EXPOSURE",
        "DOUBLE_COUNTING_RISK": "CONDITIONAL_ACCOUNTING_RULES_DEFINED_NOT_INSTANCE_CLEARED",
        "ECONOMIC_BUDGET_VALIDITY": "BLOCK_REAL_CASE_BUDGET",
        "OBJECTIVE_A_FEASIBILITY": "CONDITIONAL_SYMBOLIC; BLOCK_CURRENT_INSTANCE",
        "OBJECTIVE_B_FEASIBILITY": "CONDITIONAL_SYMBOLIC; BLOCK_COST_AND_EXOGENOUS_S_MIN",
        "OBJECTIVE_C_FEASIBILITY": "CONDITIONAL_PHYSICAL_ONLY; BLOCK_AS_ECONOMIC_PRIMARY",
        "LEXICOGRAPHIC_OBJECTIVE_VALIDITY": "CONDITIONAL_MATHEMATICAL; BLOCK_COST_LAYER_EXECUTION",
        "RECOMMENDED_PRIMARY_OBJECTIVE": "A_DESIGN_ONLY_NOT_ACTIVATED",
        "RECOMMENDED_SECONDARY_OBJECTIVE": "MIN_SAME_PREPARATION_EXPENDITURE_AT_CERTIFIED_SERVICE",
        "ECONOMIC_INTERPRETATION_SCOPE": "CONDITIONAL_PARAMETRIC; NO_REAL_ENTERPRISE_BUDGET_CLAIM",
        "CCG_REUSABILITY": "CONDITIONAL_STRUCTURE_ONLY_NEW_INTERFACE_REQUIRED",
        "MODEL_IMPLEMENTATION_READINESS": "BLOCK",
        "SOLVER_EXECUTION_AUTHORIZED": False,
    }
    decision = dict(task="Phase 2.2 B0 Economic Objective Final Selection", date="2026-12-01",
        final_selection="BLOCK_NO_CURRENTLY_ADMISSIBLE_A_B_C", conditional_target_objective="A",
        **statuses, baseline=baseline, cost_ledger_rows=len(ledger),
        current_case_observed_monetary_coefficients=0, current_case_cost_values_filled=0,
        source_publication_year_is_not_price_base_year=True,
        unknown_costs_are_zero=False, old_legacy_lex_representative_issue="OPEN_I01_NOT_REPAIRED",
        budget_account="INCREMENTAL_PREPARATION_EXPENDITURE_OR_COMMITMENT_NOT_NET_LIFECYCLE_LOSS",
        WACC_in_actual_expenditure_budget="NOT_AUTOMATICALLY_ALLOWED",
        actual_B_pre=None, actual_a=None, actual_k_P=None, actual_k_F=None,
        actual_holding_rates=None, actual_pipeline_rates=None,
        gurobi_environment_initializations=0, gurobi_calls=0, optimize_calls=0, ML_fits=0,
        formal_experiments=0, formal_model_modifications=0, formal_code_modifications=0,
        original_data_modifications=0, uncertainty_set_modifications=0, CCG_modifications=0,
        PR_created=False, PR_merged=False, stop_state="AWAITING_HUMAN_REVIEW")
    write("economic_objective_decision.json", json.dumps(decision, ensure_ascii=False, indent=2))
    print(json.dumps(dict(ledger_rows=len(ledger), required_documents=9, final_selection=decision["final_selection"])))


if __name__ == "__main__":
    main()

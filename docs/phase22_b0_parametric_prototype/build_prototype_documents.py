"""Export predeclared synthetic references and the independent prototype protocol."""
import csv
import hashlib
import inspect
import json
import sys
from dataclasses import asdict
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
sys.path.insert(0,str(ROOT / "src"))
from prefab_b0_parametric import replay, cost_ledger, build_direct
from prefab_b0_parametric.schema import SYNTHETIC
from prefab_b0_parametric.synthetic import fixtures, GIVEN_PLANS, exposure_costs
from prefab_b0_parametric.verification import enumerate_reference, assignment_certificate
from prefab_b0_parametric.phase22 import load_phase22


def text(name,value):
    with (OUT / name).open("x",encoding="utf-8") as stream:
        stream.write(value.strip()+"\n")


def csv_file(name,records):
    with (OUT / name).open("x",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def encode(value):
    return json.dumps(value,default=lambda v:str(v) if isinstance(v,F) else asdict(v),ensure_ascii=False,sort_keys=True)


def main():
    network,catalog = load_phase22(ROOT,ROOT.parent / "2020_dataset_OfAutomotiveProductionNetwork.xlsb")
    assert "gurobipy" not in sys.modules
    source = dict(source_sha256=network.source_sha256, demand=network.demand_weight, groups=len(network.groups),
                  arcs=len(network.arcs), profiles=len(catalog), periods=network.periods,
                  catalog_sha256=hashlib.sha256((ROOT / "artifacts/v25_phase22_20261110_222857/formal_managerial_scenario_grid.csv").read_bytes()).hexdigest(),
                  ordinary_battery_credit=0, case_model_rows_built=0, case_optimization_calls=0,
                  calendar_map="pre relative tau0=raw60;post raw61..74 maps to relative1..14;no60periodgap")
    text("phase22_adapter_identity.json",json.dumps(source,ensure_ascii=False,indent=2))
    manifest, expected, results, serialized = [],[],[],[]
    witness_count = row_count = 0
    for f in fixtures():
        spec, costs = f.spec,f.costs
        serialized.append(dict(case_id=f.id, scope=SYNTHETIC, preparation=asdict(spec), costs=asdict(costs),
                               recourse=asdict(f.micro), profiles=[asdict(p) for p in f.profiles],mode=f.mode))
        manifest.append(dict(case_id=f.id,purpose=f.purpose,scope=SYNTHETIC,kind="EXHAUSTIVE_SYNTHETIC_REFERENCE",formulation=f.mode,
            W=spec.window,S_pre=spec.supply,C_pre=spec.production,F_pre=spec.transport,
            component_limits=encode(spec.components),budget=str(spec.budget),alpha=str(costs.alpha),beta=str(costs.beta),
            node_pipeline_rates=encode(costs.charges),production_rate=spec.production_rate if spec.production_rate is not None else "NULL_Q_TOTAL_ONLY",
            transport_rate=spec.transport_rate if spec.transport_rate is not None else "NULL_Q_TOTAL_ONLY",
            allowed=encode(spec.allowed),dues=encode(f.micro.dues),candidate_profiles=encode([asdict(p) for p in f.profiles])))
        expected.append(dict(case_id=f.id,scope=SYNTHETIC,reference_kind="HAND_REASONING_FIXED_IN_SYNTHETIC_PY_BEFORE_ENUMERATION",
            expected_worst_service=f.expected_service,expected_min_cost=str(f.expected_cost),
            expected_R1=encode(f.expected_policies),expected_exposure="NULL_POLICY_DEPENDENT",
            rationale=f.purpose+"; source lead20/1/1 and BOM10/6/4; see specification reference reasoning"))
        result = enumerate_reference(spec,costs,f.micro,f.profiles,f.mode)
        assert (result.value,result.cost,result.cost_optimal) == (f.expected_service,f.expected_cost,f.expected_policies),f.id
        direct = build_direct(f.micro.network(),f.profiles,spec,costs,f.mode)
        for x,record in result.references.items():
            assignment = assignment_certificate(direct,spec,record["plan"],f.micro,f.profiles,record["q"])
            assert direct.model.audit(assignment) == [],f.id
            assert direct.refs["cost"].value(assignment) == record["cost"]
            witness_count += 1
            row_count += len(direct.model.rows)
        results.append(dict(case_id=f.id,scope=SYNTHETIC,certificate="EXACT_FINITE_ENUMERATION_NOT_SOLVER_STATUS",
            value=result.value,minimum_cost=str(result.cost),R0=encode(result.service_optimal),R1=encode(result.cost_optimal),
            R0_coordinate_ranges=encode(result.coordinate_ranges(False)),R1_coordinate_ranges=encode(result.coordinate_ranges()),
            feasible_preparation_trajectories=result.feasible_plans,distinct_policies=len(result.references),
            direct_variables=len(direct.model.variables),direct_rows=len(direct.model.rows),reference_match=True,
            all_projected_policy_witnesses_pass_exact_direct_rows=True))
        if f.id == "V05":
            text("synthetic_direct_V05.json",json.dumps(direct.model.to_dict(),ensure_ascii=False,indent=2))
    for key,given in GIVEN_PLANS.items():
        f = fixtures()[4]
        prepared = replay(f.spec,given["plan"])
        assert prepared.policy == given["policy"] and prepared.exposure == given["exposure"]
        cost = cost_ledger(exposure_costs(T=F(1,2)),"P2",prepared)["total"] if key == "V16" else cost_ledger(f.costs,"P1",prepared)["total"]
        manifest.append(dict(case_id=key,purpose=given["purpose"],scope=SYNTHETIC,kind="GIVEN_TRAJECTORY_NOT_OPTIMALITY_CLAIM",formulation="P2" if key == "V16" else "P1",
            W=22,S_pre=1,C_pre=1,F_pre=1,component_limits="[10,6,4]",budget="3",alpha="0" if key == "V16" else "1",beta="0" if key == "V16" else "1",
            node_pipeline_rates="T=1/2,others0" if key == "V16" else "NONE_BASE_ONLY",production_rate="NULL_Q_TOTAL_ONLY",transport_rate="NULL_Q_TOTAL_ONLY",
            allowed="[true,true,true]",dues="[3]",candidate_profiles="GIVEN_PLAN_REPLAY_ONLY"))
        expected.append(dict(case_id=key,scope=SYNTHETIC,reference_kind="HAND_GIVEN_TRAJECTORY",
            expected_worst_service="NULL_NOT_AN_OPTIMIZATION",expected_min_cost="NULL_GIVEN_COST="+str(cost),
            expected_R1="NULL_GIVEN_ENDPOINT="+encode(given["policy"]),expected_exposure=encode(given["exposure"]),
            rationale=given["purpose"]+"; no claim the early holding plan is optimal"))
    csv_file("synthetic_verification_manifest.csv",sorted(manifest,key=lambda r:r["case_id"]))
    csv_file("hand_calculated_reference_results.csv",sorted(expected,key=lambda r:r["case_id"]))
    csv_file("synthetic_enumeration_results.csv",results)
    text("synthetic_instances.json",json.dumps(serialized,default=lambda v:str(v) if isinstance(v,F) else asdict(v),ensure_ascii=False,indent=2))
    parameters = [
        ("BOM","b_i","complete kit input coefficients","component/kit","10|6|4","SOURCE_PHYSICAL","XLSB BOM/operations;phase22 adapter"),
        ("LEADS","l_U,l_P,l_F","upstream component flow;Pack processing;T1-OEM transportation","source_period","20|1|1","SOURCE_PHYSICAL","XLSB arcs.process_lead_time_l_ij"),
        ("W","W","free preparation window beforetau0","source_period","SYMBOLIC;tests19..23","SCENARIO","lead sums20/21/22;not supplierlead=warningwindow"),
        ("S_PRE","S_pre","dedicated complete-kit supply commitment","kit/window","SYMBOLIC;test0..4","SCENARIO","not ordinary initial stock or enterprise procurement"),
        ("COMP_PRE","S_i","individual component commitment","component/window","SYMBOLIC;testbom_or_shortage","SCENARIO","N<=min floor(S_i/b_i)"),
        ("C_PRE","C_pre","dedicated protective preparation production quota","Pack/window","SYMBOLIC;test0..2","SCENARIO","not actual spare capacity;not post294"),
        ("F_PRE","F_pre","dedicated protective preparation transportation quota","Pack/window","SYMBOLIC;test0..1","SCENARIO","not actual spare freight capacity"),
        ("RATE_PRE","cbar,fbar","optional uniform each-period throughput,QR variant","Pack/source_period","NULL_Q or explicit1_SYNTHETIC","SCENARIO","not a fixed opportunity calendar"),
        ("ALPHA_COST","alpha","incremental processing/complete-kit referencecost","dimensionless","None_SYMBOLIC;test0,1,2/3","SCENARIO","not legacytotalPack/Cellratio andnot quota ratio"),
        ("BETA_COST","beta","incremental transportation/complete-kit referencecost","dimensionless","None_SYMBOLIC;test0,1,1/7","SCENARIO","not normalized-budgetbeta used inpreviousaudit"),
        ("B","B","normalized preparation proxy expenditure limit","complete_kit_reference_cost","SYMBOLIC;test0..5","SCENARIO","not realUSD or enterprisebudget"),
        ("H_NODE","H_C,H_T,H_O","mutually exclusive node exposure","kit_or_Pack*source_period","DERIVED_FROM_FLOW","DERIVED","t=-W..-1;excludezeroendpoint"),
        ("H_PIPE","H_U,H_WIP,H_V","upstreamtransit,WIP,Packtransit exposure","kit_or_Packeq*source_period","20N|P|F","DERIVED","fixedleads;not principalpurchasedagain"),
        ("H_RATE","h_n","six explicitly declared scenario exposure charges","normalized_cost/(state_unit*source_period)","None_design;P2requiresall6includingexplicitzeros","SCENARIO","separatekinds:nodeholding,WIPcapital,transitcapital;no WACC/paymentclaim"),
        ("D","D","complete-network ontime vehicle demand","vehicle","3003_REAL;1..2_SYNTHETIC","SOURCE_PHYSICAL_OR_SYNTHETIC","do not transfer synthetic results to realnetwork"),
        ("L1","gamma_t","cumulative release of preprepared terminalC","dimensionless","FROZEN_CATALOG;micro1_or1/4","FROZEN_STRESS_OR_SYNTHETIC_TEST","K=floor(gamma*C);not new Cell receipts"),
        ("A_Q","qualified_receipt_at_0","completed/arrived/qualified before revelation","explicit_boolean","True_SYNTHETIC_ASSUMPTION","SCENARIO","unknown refusesnumericinstantiation"),
    ]
    csv_file("parameter_semantics_and_units.csv",[dict(parameter_id=a,symbol=b,meaning=c,unit=d,value_or_design=e,evidence_class=f,source_and_limits=g) for a,b,c,d,e,f,g in parameters])
    from prefab_b0_parametric import preparation,direct,verification,phase22
    trace = [
        ("F01-F06","pre-tau u,p,f and stocks","replay",preparation.replay,"Plan;sourceleads;componentquotas","V02,V03,V04,V07,V08,V14,V16"),
        ("F07-F08","dedicated resources,Q/QR","structural_bounds",preparation.structural_bounds,"Preparation;not case sparecap","V06,V09,V10,V19,V20,V21"),
        ("F09-F11","pipeline and exposure","replay",preparation.replay,"mutuallyexclusive trace","V14,V16,V17"),
        ("F12","P0 endpoint projection","aggregate_feasible",preparation.aggregate_feasible,"Q-only;nonbindingprestorage","projection tests W19..23"),
        ("C01","one acquisition and flow incremental costs","cost_ledger",preparation.cost_ledger,"alpha,beta explicit synthetic","costbridge andduplicationtests"),
        ("R01","L1floor,fullnetworkBOM,caps,stock,dues","build_direct",direct.build_direct,"same Phase22dataclasses;frozenriskcatalog","V05,V11-V13;enginebranch/lockedboundtests"),
        ("OBJ","strict maxservice then mincost;R0/R1","enumerate_reference",verification.enumerate_reference,"micro only;complete policy projection","V15;noepsilon objective tests"),
        ("CERT","exact rational row audit of independentwitness","assignment_certificate",verification.assignment_certificate,"microDP+preflowreplay","all19referencecases"),
        ("SOURCE","frozenfullnetwork RSP-C adapter","load_phase22",phase22.load_phase22,"915manifestentries,5registeredcodehashes,XLSB","phase22_adapter_identity.json;no realmodel solve"),
    ]
    csv_file("model_traceability_matrix.csv",[dict(equation_id=a,module=b,interface=c,code=str(Path(inspect.getsourcefile(d)).resolve()),line=inspect.getsourcelines(d)[1],data=e,verification=f) for a,b,c,d,e,f in trace])
    for filename,content in DOCUMENTS.items():
        text(filename,content)
    baseline = json.loads((OUT / "baseline_identity.json").read_text(encoding="utf-8"))
    decision = dict(task="Phase2.2 B0 Parametric Prototype Development",date="2026-12-01",
        REAL_CASE_ECONOMIC_CALIBRATION="BLOCK_NO_NEW_DIRECT_EVIDENCE",
        REAL_CASE_OPERATIONAL_CALIBRATION="BLOCK_NO_NEW_DIRECT_EVIDENCE",
        PARAMETRIC_RESEARCH_SPECIFICATION="PASS_SCOPED_FREE_TIMING_Q_QR_AND_RSP_C",
        PROTOTYPE_IMPLEMENTATION="PASS_SOLVER_NEUTRAL_DIRECT_SPEC_AND_EXACT_LEDGER",
        SYNTHETIC_VERIFICATION_READINESS="PASS_PREDECLARED_REFERENCES_ENUMERATION_AND_ROW_WITNESSES",
        FORMAL_PAPER_EXPERIMENT_READINESS="BLOCK_PENDING_INDEPENDENT_REVIEW_AND_PARAMETER_PROTOCOL",
        SOLVER_EXECUTION_AUTHORIZED=False,
        solver_backend="NOT_IMPLEMENTED_NOT_AUTHORIZED;DIRECT_INTEGER_ROW_SPEC_ONLY",
        synthetic_optimum_cases=19,synthetic_given_trajectory_cases=2,
        all_reference_matches=True,exact_direct_witness_assignments=witness_count,exact_rows_checked_across_witnesses=row_count,
        real_case_direct_models_built=0,real_case_optimization_runs=0,
        phase22_adapter=source,protected_existing_inputs=baseline["protected_inputs"],
        old_I01="UNCHANGED_IN_ARCHIVE;NEW_PROTOTYPE_RETAINS_ALL_R1_POLICIES",
        cost_evidence_rows_read=51,old_cost_ledger_rows_read=36,
        synthetic_values_not_paper_baselines=True,calendar_added=False,minimum_residence_added=False,
        normal_business_scheduler_added=False,frozen_uncertainty_changes=0,formal_model_changes=0,
        BOM_changes=0,CCG_changes=0,existing_data_changes=0,
        gurobi_imports=0,gurobi_environment_initializations=0,gurobi_calls=0,optimize_calls=0,ML_fits=0,
        formal_paper_experiments=0,PR_auto_merge=False,
        stop_state="READY_FOR_INDEPENDENT_PROTOTYPE_REVIEW_NOT_SOLVER_EXECUTION")
    text("prototype_decision.json",json.dumps(decision,ensure_ascii=False,indent=2))
    print(json.dumps(dict(reference_cases=19,given_plans=2,witnesses=witness_count,rows_checked=row_count,source_adapter=source)))


DOCUMENTS = {
"prototype_model_specification.md": r"""
# B0-Parametric独立原型规格 v0.1

本轮研究权限明确调整：真实企业成本、剩余能力、机会日历不再是参数化数学原型开发的必要条件。旧经济/运营校准BLOCK保持；新原型按明确数学假设独立验收。研究仍为Buffer form×Buffer position×Disruption location，不建立正常订单/机器/车辆排程。

## 1. 版本和实现边界

独立命名空间`src/prefab_b0_parametric`。`schema/preparation/linear/direct/phase22/verification/synthetic`分别定义精确参数、物料回放、整数模型行、完整Direct规格、冻结源适配、受限枚举和合成实例。无Gurobi或其他求解API、无optimize/fit；Direct是**可逐行核验的精确分数MILP规格**，尚无求解器后端。不得把规格构造或有限枚举称为已执行Direct MILP。

正式基线仍为HEAD02143f46cab6e6a173a0f495e21b20d21311096f及`artifacts/v25_phase22_20261110_222857`。适配器不导入旧runner或prefab_v25.model；核验冻结清单、5份登记代码和原XLSB，用原纯数据编译器保留11弧、28组/3003BEV和全部其他BOM分支。仅按既有RSP-C排除普通电池库存/历史流/外部信用。读取55个原风险档案并保留文件哈希，调用者必须显式选择冻结子集；不自动池化55档案，不引入Γ或其他版本结果。

合成实例仅为SYNTHETIC_VERIFICATION_ONLY，数量1/2/4、α/β/收费、资源、短风险期均为测试值，不是论文基准。微型风险使用同样L1累计放行、L2生产/L3运输机制及1或1/4因子；它们是独立微型机制夹具，不改正式55档案。实例把其他物料设为不涉及的单电池链定义，仅该夹具允许微型DP；正式Direct规格仍保留完整源网络/BOM。

## 2. 共同第一阶段

C是PROD完整10/6/4组件kit，T是T1完成Pack，O是OEM已到达且具备A_Q资格的Pack。一kit转一Pack，不是一颗电化学Cell。上游流转、Pack加工、T1-OEM运输分别20/1/1**源期**，源期日长不猜。τ=0，0⁻先合格收货再揭示风险。原始期60对应相对τ=0；源适配保留61..74作为风险后标签，分别映射相对1..14，绝不表示风险后额外等待60期。准备负时标加60可与原始标签对齐。

P1/P2保留每个s=-W,...,-1。共同非负整数u_s（取得并从上游发出kit）、p_s（Pack投产）、f_s（Pack发运）无ω下标。固定延迟的完成量分别u_(t-20)、p_(t-1)、f_(t-1)。启动量在窗口外为0；正量必须s+lead≤0，0时只收货，不新开工/发运。所有专用开盘库存为0，无期前正常订单消耗、报废或跨τ管道；准备仓位非约束为明示的参数化模型假设，不是企业事实。

\[
C_s=C_{s-1}+u_{s-20}-p_s,\quad I_{i,s}=b_iC_s,\quad b=(10,6,4),
\]
\[
T_s=T_{s-1}+p_{s-1}-f_s,\quad O_s=O_{s-1}+f_{s-1},\quad C_s,T_s,O_s\ge0.
\]

先收当期到货再扣启动投入；投产立即消耗10/6/4组件，未完工不计T；发运即扣T，未到达不计O。终端t=0按同余额式只收货，x=(C0,T0,O0)。资格A_Q是必须明示的适用前提；unknown/false拒绝数值化，不以未知验收期填0。

\[
N=\sum u=C_0+T_0+O_0,\quad P=\sum p=T_0+O_0,\quad F=\sum f=O_0.
\]
\[
N\le S_{pre},\quad b_iN\le S_i,\quad P\le C_{pre},\quad F\le F_{pre}.
\]

专用研究配额不称剩余能力。Q为总配额；可另显式启用QR：每个合法期均p_s≤cbar、f_s≤fbar，无禁用日期或最低驻留。P0只适用于Q，不假装等价QR。

## 3. P0/P1/P2

P0保留端点x及上述总配额、支持和预算。W<20仅零库存；W20仅C；W21允许C/T；W≥22允许C/T/O。在零跨τ、固定提前期、无日期供应/仓位阻碍、Q可集中使用和同基础费用下，P0与P1可行端点投影及两层目标集合相同。见证：C份u_-20，T份u_-21/p_-1，O份u_-22/p_-2/f_-1。节点H全0是合法JIT，不能删除；P1仍记录20N/P/F的管道暴露。平台结论只属这些结构条件，不是企业准备窗口。

P2在同P1物理域上加六状态暴露收费。U_s=Σ_(r≤s<r+20)u_r，WIP_s=Σ_(r≤s<r+1)p_r，V_s=Σ_(r≤s<r+1)f_r；H_n=Σ_(s=-W)^(-1)I_(n,s)，不多算0端点。H_U=20N、H_WIP=P、H_V=F，节点与管道互斥。C/U按kit·源期，T/O/V按Pack·源期，WIP按Pack-equivalent·源期；总暴露校验只在一kit→一Pack的谱系等价单位中相加，不相加实物体积。

P2同预算非负费用使可负担域缩小，不能把成本效应说成物理时间不可行。Q下仅节点收费时每端点有零节点H见证，P1/P2最低成本端点集合不变。QR有限吞吐可能使两Pack不能都最后完工，产生非零节点H，而无需日历或驻留限制。该QR假设独立声明，不能用来暗中制造位置优势。

## 4. 风险后完整Direct块

对每ω保留独立整数生产/运输发运、库存、合格外部供应、订单服务y。只有共同准备x跨入；T0/O0注入原对应节点，C0不再加到可用期初，仍受
\[
K_{tω}=\lfloor\gamma_{tω}C_0\rfloor,\quad A_{itω}=b_i(K_{tω}-K_{t-1,ω}).
\]
用整数余数0≤num(γ)C−den(γ)K≤den(γ)−1精确表达floor。保留原组件可用库存+b_i(C−K)≤原库存上界，锁定和已释放材料不重复。其他完整BOM、各弧容量/组界/SKU界、原库存上下界、原历史非电池到货、提前期和交期均保留。L2只乘生产弧能力，L3只乘运输弧能力，不改L1为收货冲击。

发运时扣BOM投入，t+lead到货；零提前期装配同事件完成，组服务总量≤订单数，只有t≤due计服务。Y不可行时不能伪造Q=0；微型参考有明确零行动可行前提，不能泛化到完整网络。

\[
Q_ω(x)=\max_{y∈Y(x,ω)}S(y),\quad V^*=\max_{w:G(w)≤B}\min_ωQ_ω(φ(w)).
\]
Direct每风险一个完整块，Z≤S(yω)，第一层maxZ；第二层必须固定认证V*再min同G。不用ε，保留R0服务最优和R1最小支出**全部端点**及坐标范围。排序输出仅为稳定序列，不选择lex政策作为位置优势；旧I01在正式档案仍开放，未被本原型静默修复。

## 5. 人工参考与验证边界

V01零缓冲服务0；V02 C1需风险后加工1期、运输1期，due3可交1；V03 T1经运输于2交付，费用2；V04 OEM1于1可交，费用3。V05同时面对三层机制时OEM1保护1。V06缺第2组件无法形成kit；V07/V08分别W20无法T、W21无法O；V09/V10各专用配额0阻断对应形成。

V11 C1在γ=1/4时floor=0；V12/V13单位风险后能力×1/4下整数输出0，对应C/T无法履约。V14合法JIT节点H0、管道20/1/1；V15 α=β=0时T1/OEM各1同服务同成本，两者都保留。V16给定早完工T1持有1期，不声称该轨迹最优；V17管道收费1+1/2+1/2叠加基础3，共5。V18预算0仅零政策；V19仅准备加工/运输配额0不禁Cell，风险后正常加工仍可服务。V20/V21在相同QR资源/B=2下，P1可形成T2服务2，P2增加必要持有收费后只能服务1；差异来自费用预算而非删时间机会。

19个最优性参考用显式受限有限枚举验证，另2个给定轨迹回放；微型后追索穷尽离散生产/发运/按期订单子集，无贪心服务公式。所有可行端点的最低费用见证回放到另一套完整Direct行，精确有理数残差为0。该双路径核验不是第三方独立验收，也不证明完整3003辆实例的最优性。完整源适配仅静态读取，未建/求真实案例数值模型。
""",
"normalized_cost_accounting.md": r"""
# 标准化统一费用账本

c_C=1对应完整10/6/4组件kit参考取得费，不是单颗Cell或1美元。α是每Pack增量加工/kit参考费，β是每Pack增量运输/kit参考费。为避免旧文档符号冲突，准备能力比例记ρP=C_pre/D、ρF=F_pre/D，预算比例记b_budget=B/D；不把此前β预算或alpha能力直接作为本α/β。

\[
G_0(w)=N+αP+βF,\quad(c_C,c_T,c_O)=(1,1+α,1+α+β).
\]
由于N=C+T+O、P=T+O、F=O，端点总值与流量增量账代数一致，但**只记流量账一次**，不再加端点总值。`cost_ledger`返回取得、加工、运输及逐状态收费分项；相同物料本金不在Cell、WIP、T1、在途、OEM反复购入。

P0/P1只用G0；P2为G2=G0+Σh_nH_n。P2必须明确六个率（有意的0也要声明），重复状态收费拒绝；不静默把NULL补0或忽略P1非零收费。`Costs()`保留α/β=None；编译数值实例前必须显式给出精确分数。测试的α/β=0/1及1/2、1/20等收费都标合成，不来自工资/商价差或真实融资；未修改36项台账及51条证据。

|类别|本原型处理|可作解释|
|---|---|---|
|实际新增采购/加工/运输支出|现实数值和范围仍未校准|本原型不声称提供企业付款金额|
|材料本金/资产占用|N及互斥状态谱系作为实物/价值基准|不把资产本金在每期当新支出|
|节点持有|C/T/O各自hH，kind=NODE_HOLDING|独立情景资源收费，不宣称实际仓租/保险|
|WIP占资|h_WIP H_WIP，kind=WIP_CAPITAL|情景收费；不是实测贷款或重复成品本金|
|上游/Pack在途占资|h_U H_U、h_V H_V，kind=TRANSIT_CAPITAL|产权/付款未知，不能称企业真实融资费用|
|资金机会成本/WACC|不自动加入上述支出，也不支持重贴标签|如以后启用独立估值层，须另审账户，不能同借款/持有重复|

统一单位为完整kit参考费；所有h的单位为参考费/(相应物料单位·源期)，不换成美元/日或强定源期日长。现阶段数值收费解释仅为SCENARIO_PROXY_NOT_ACTUAL_PAYMENT_OR_WACC。真实支出、机会成本、资本存量三种现实概念通过kind、单位和禁止重标签区分，本轮不开发未被证据支持的真实财务账户。

Q下管道费用可合并为(1+20h_U)N+(α+h_WIP)P+(β+h_V)F，表明有效系数共线，不证明分项实测可识别。节点费在合法JIT下可能不改变最优端点，必须接受这种负结果。QR可出现必要持有，但不得根据结果挑选收费制造换位。

统一经济目标仍A：在G≤B下max最坏按期服务，再固定认证V* min同G。预算有余不强制花完，等费政策不任意淘汰，所有R0/R1坐标界分别保存。真企业成本/预算BLOCK不再阻止这一规范性数学原型。
""",
"preparation_capacity_bounds.md": r"""
# 专用准备资源的结构边界

N是采购/上游发出完整kit，P是风险前Pack开工量，F是T1发运量。S_pre、逐组件S_i、C_pre、F_pre是专门划拨的研究配额，不是企业实际剩余能力。没有把风险后294Pack/期或供应弧2058组件单位移入风险前，没有引入正常生产/运输调度。

实际严格物理关系：N=C+T+O、P=T+O、F=O，0≤F≤P≤N，N≤S_pre，b_iN≤S_i，P≤C_pre，F≤F_pre。三组件只有全部10/6/4配齐才能形成kit，不能按总组件数平均替代。缺第2组件1单位的测试说明即使另两组件充足，也不能准备一个完整kit。

对本原型非负费用且取得单价归一为1，必要上界为Nmax=min(S_pre,min_i floor(S_i/b_i),floor B)。W<20则Nmax=0；W≥21时Pmax≤min(Nmax,C_pre)，否则Pmax=0；W≥22时Fmax≤min(Pmax,F_pre)，否则Fmax=0。这些是必要界，不自动保证存在全部组合的联合时序。

最早路径：上游→C为20，C→T再1，上游→OEM再1，共22源期。W20只能C，W21首次T，W22首次OEM。在Q、可集中使用、无额外供应/仓位限制下W>22是端点可达性平台，但早形成/暴露轨迹仍增加。QR若有统一速率，风险前生产合法启动期最多max(W−20,0)个，运输最多max(W−21,0)个，故再有P≤cbar max(W−20,0)、F≤fbar max(W−21,0)。联合流水约束可更紧，数量多时需要长于单件临界窗口。

需求D=3003来自原BEV订单，每车1Pack；(10D,6D,4D)=(30030,18018,12012)是无冗余完备用料需求，不等于准备能力。P或O超过D对单调服务常可取不超过D的有效代表，**不是无条件物理上限**，不能删除完整最优集合。冻结风险最小正L1因子1/4时C=4D足以释放D仅是条件性服务代表上界；源库存界和风险/最优集合域仍要核验，γ=0或其他机制不得套用。

研究情景应从明确配额及这些必要界建立可行小域，区分：源BOM/提前期事实、严格关系、专用配额情景、企业真实资源。真实后者仍BLOCK。现有微型N≤4/W≤24只为穷尽核验资源和时间语义，不是论文规模或真实利用率范围，也不是将实际D改小后声称企业校准。
""",
"solver_validation_protocol.md": r"""
# 下一阶段小规模求解验证协议 v0.1（仅设计，未授权）

本轮只执行无求解器有限枚举与行残差检查。下一阶段须先独立验收原型，再显式授权新增求解器适配；当前没有Gurobi后端/许可证探针或optimize入口，execution_authorized始终false。不得跳过授权自动求解。

## 1. 冻结输入与任务

输入为src/prefab_b0_parametric代码哈希、tests/test_b0_parametric.py、synthetic_instances.json、synthetic_verification_manifest.csv、人工预期CSV和synthetic_direct_V05.json及清单。19个优化微型单元、2个给定轨迹按ID一次覆盖，不追加“容易出现换位”的场景。α/β=0是明示等价边界；非零成本/收费和QR单元均事前写入synthetic.py，不依据求解结果扩网格。正式55档案、真实数据及原模型保持原哈希。

1. V01–V05：无缓冲/C/T/O/联合三层保护；核验人工V*、G*和全部R1。
2. V06–V10：逐组件缺料、窗口不足、生产/运输配额不足；不伪造负库存或未完工到位。
3. V11–V13：L1已准备C仍锁定、L2/L3整数容量；核验K=floor(γC)余数与释放增量。
4. V14/V16：给定合法JIT及早完工非零H；这两项只验可行轨迹/费用，不宣称给定早轨迹最优。
5. V15：保留T1/OEM等服务等费两政策，R1坐标T/O各0..1；不复用旧minO代表规则。
6. V17–V19：管道费用单列、零预算/能力及零准备加工不禁C；材料本金只计一次。
7. V20/V21：同QR物理域P1/P2费用预算差，不能混同P0/Q；不得增加最低驻留或固定日历。
8. W19/20/21/22/23：P0/P1端点全集、V*、G*、R0/R1条件性等价；P0拒绝QR。Q下仅节点收费P2须保留JIT等价；管道费用对照按同费用有效系数另核。
9. STATIC_A：静态预置库存对照与“经济目标A”分名。V07给定T1可在风险后服务1，但W20的B0不能从上游形成T1。静态原型不带形成时间/资源时只是放松，不作公平位置优势结论；施加相同可达端点/费用域后才应与P0等价。
10. 增加一个合成缺发动机分支的行审核负例，确认完整Direct不删除其他BOM；锁定组件也受原库存界。此类变异只属合成测试，不改实际BOM。

## 2. 后续Direct MILP正确性基准

后端只翻译既有LinearModel的整数/上下界/精确分数行。行及费用层按分母LCM缩放成整数，禁止重新写另一套物料或风险计算。先maxZ，精确认证V*后增加Z=V*，再min同G；不得ε加权。为每个R0/R1分别用坐标min/max和政策投影枚举排除约束确认全集，时间轨迹不算独立政策。只求一次最优见证不完成集合验收。

拟议资源仅供下阶段批准：单worker/Threads1、Seed0，单层TimeLimit30秒，SoftMemLimit1GB、MemLimit2GB，MIPGap/MIPGapAbs0，FeasibilityTol/IntFeasTol/OptimalityTol1e-9；版本/许可证记录需实测，不在本轮初始化。内存为求解器环境限制，不是整个Python进程绝对上限。任何参数不支持、超时或未认证即保留失败/PARTIAL，不自动提限；后端实现与资源命令还需独立验收。

认证至少包括OPTIMAL状态、零配置gap、目标/界一致、按整数和有理数回放的全部约束残差0、与既有有限枚举的V*/G*/R0/R1完全一致。浮点状态不是数学证明替代品；微型精确最优性最终以已穷尽参考交叉确认。超时/状态异常不得标为认证标签，不能将不可追索样本悄悄当0服务或删除。

逐样本记录schema：instance/code/input/risk/cost/resource哈希，mode，scenario-free pretrace，逐情景posttrace，Z、G分项、bound/gap/status、物料/时间/非预见/费用残差、R0/R1坐标界和计数，日志、耗时、内存及原始错误。不同数据/目标层/费用范围的缓存不复用。禁止当前真实数据结果标签迁入微型证明。

## 3. C&CG和解析式边界

先Direct，不开发新正式C&CG。旧Phase2.2解析式只在已认证源域内成立；新准备域、库存上界、QR形成费和端点投影需重新证明。微型后追索DP只是已明示的电池链小域参考，不能当全网络Oracle或沿用旧16个服务别名。

只有Direct/准确投影方法在实际批准规模下出现可测瓶颈后，才评估完整块C&CG是否必要。新增准备/暴露在共同Master，零跨τ时Oracle仅接收φ(w)，L1/L2/L3保持；IP追索不能无证明LP对偶化。旧割须有相同风险/目标/端点包含域证明；max服务MP给UB，固定服务min费用MP给LB，分层分别认证。有限冻结场景完整块可保条件性精确收敛，不为了算法扩大Ω。

本协议完成不是求解授权；停在独立验收。本次正式论文实验、Gurobi/optimize、ML、正式模型/风险/BOM/CCG修改均0。
""",
}


if __name__ == "__main__":
    main()

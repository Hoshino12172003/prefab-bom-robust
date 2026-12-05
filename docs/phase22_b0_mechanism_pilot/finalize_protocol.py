"""Write the mechanism protocol and verify protection without a solver."""
import json
import subprocess
import sys
from pathlib import Path
from prepare_protocol import ROOT, OUT, read_csv, csv_out, write_json, sha

sys.path.insert(0,str(ROOT / "src"))
from prefab_b0_mechanism.case_adapter import identity
from prefab_b0_parametric.backend.mapping import backend_code_identity


def text(name,value):
    (OUT / name).write_text(value.strip()+"\n",encoding="utf-8")


def main():
    load = lambda name:json.loads((OUT / name).read_text(encoding="utf-8"))
    p = load("pilot_protocol_identity.json")
    facts = load("automotive_case_facts.json")
    tasks = load("frozen_pilot_task_specifications.json")
    shapes = load("solver_neutral_model_size_measurements.json")
    assert identity(tasks) == p["frozen_task_specifications_sha256"]
    assert sha(OUT / "pilot_task_manifest.csv") == p["task_manifest_sha256"]
    assert len(tasks) == 289 and sum(t["maximum_optimizer_calls"] for t in tasks) == 1420
    assert all(t["execution_authorized"] is False for t in tasks)
    scientific = []
    for claim,required,current,missing,risk in [
        ("RQ1 Cell vs completed Pack","same-budget terminal ablations+R1 composition ranges","synthetic correctness only","M2 Cell/T1/OEM/Full;certified N/P ranges","Do not infer form preference from one representative"),
        ("RQ2 T1 vs OEM position","same-Pack supports,cost account and risk;R1 substitution","full case mapping statically valid","M2 and M5 R1 ranges/small optimal faces","T1 may remain an intermediate benchmark;negative evidence retained"),
        ("RQ3 risk matching","frozen family-specific design and fixed-preparation cross-risk Q matrix","55 original distinct physical vectors","M3 4 optimization environments and220 fixed-witness evaluations","No foreknowledge claim;ties limit witness-level transfer conclusions"),
        ("B0 formation matters","same-account A relaxation and reachability/worst-service difference","synthetic examples not automotive proof","M1 path windows and dedicated quotas","No presumed improvement;A is upper bound on realizable guarantee"),
        ("Time exposure adds economic mechanism","Q/QR separated;P2 zero control;quantity vs composition","V21 synthetic exposure mechanism","M4 Q/QR matched domains;R1 N/P ranges","Pipeline reweighting is not independent temporal-position evidence"),
        ("Exact solution needs an algorithm","case-domain recurrence audit and actual Direct resource evidence","old Phase22 analytically reducible","StageM1 new certification and timing","No C&CG novelty claim;do not create redundant scenarios")]:
        scientific.append(dict(claim=claim,required_evidence=required,current_evidence=current,missing_experiment=missing,review_risk=risk))
    csv_out("claim_evidence_matrix.csv",scientific)
    text("mechanism_pilot_protocol.md",f"""
# Phase 2.2 B0-Parametric机制探索协议 v0.1

Detected axes: task_type=optimization; evidence_type=baseline/ablation/complexity; failure_mode=overclaimed-results; stage=planning.

## 1. 冻结研究与证据边界

研究主线为 **Buffer form × Buffer position × Disruption location**。RQ1在有限准备资源和预算下选择组件或已完成Pack；RQ2比较同为Pack的T1/OEM位置；RQ3研究冻结风险位置、持续期和恢复轨迹对这些选择的条件性影响。风险前聚合生产/运输只形成保护库存，不开展机器、工序、车辆或正常订单调度。

前轮19/19合成最优性实例、2/2给定轨迹、76模型/2621真实optimize及11,802保护文件已从实际清单和结果重新核验。本轮再保护合成包及全部原始输入共17,605文件。V15等服务等费政策仍为T1/OEM两端点，V21原P2服务仍为1；旧答案未改。本轮不新增正确性夹具来代替研究设计，不重新求服务值。

正式来源是`artifacts/v25_phase22_20261110_222857`及5份登记代码、原XLSB哈希。正式BEV实例为**3,003 VIN/28严格等价组**，非715。源全部订单28,000不等于本RSP-C研究的订单域。12节点/11弧/154弧期/87,059原BOM行；本BEV编译网络119配方/205投入项，未把原BOM、V3配方数、节点数混为一层。

**915是清单条目：Phase22清单82条＋四份上游清单833条；不是915个风险场景。** 正式风险目录55个不同逐期向量：NR1，L1/L2/L3各18（27突变核心＋27渐进恢复＋NR）。本轮显式定义ALL55为这些现有向量的并集，不宣称原正式管理实验已把55个标签共同maximin，也不把它们当55个独立证据单位。原16个服务别名只在旧受审域认证，不自动重用。无新事件、无Γ定义或风险因子变更。

## 2. 汽车案例M0接入与保留范围

新增独立`src/prefab_b0_mechanism/case_adapter.py`封装原纯数据Phase22加载器及B0规格，不修改任一原模块。逐项比对源编译数据与RSP-C：全部非电池生产运输BOM、逐期能力、SKU/组界、库存上下界、订单VIN/交期/配方和服务权重保持。28组不是同质需求替代，各组仅在原聚合签名相同才合并。

原RSP-C就已排除原表电池库存数量1912（仅原始异物料数量汇总，**不能换算成1912套kit**）、11条电池历史流和3个电池外部入口。不能把这些原信用加回B0又声称同一实例。保留非电池78个正库存记录、数量合计22,000（异物料，仅审计汇总）、106条历史流及窗口到货数量合计40,000（同样不代表Pack）。正常外部入口是资格而非已有正常供应计划。No-buffer保护服务为0的结构不代表企业正常营运为0。

源期60为开盘；后追索保留61..74，相对1..14，τ=0为风险揭示边界。上游流转20、Pack加工1、T1→OEM运输1源期；未知源期日长仍NULL。C是PROD的完整10/6/4组件kit，T为T1已完成Pack，O为zp7已到达且满足模型可用资格的Pack。合格完成/零跨τ管道和准备仓位非约束是研究前提，不是已取得企业验收实测。

L1保持`K_tω=floor(γ_tω x_C)`累计放行，Cell不重复加到可用初始库存；L2只影响原Pack生产弧，L3只影响T1→OEM运输弧。揭示后可依完整已知轨迹追索；准备流和状态场景无关。幅度、起点1、持续4/7/11、恢复全部逐项取原factor_paths，保留压力测试标签，不称真实事件校准。

M0已构建A/P0/P1/P2的真实汽车数据**求解器无关规格**，在NR上逐列逐行后追索签名一致，并测量4/19/55场景规模。这证明表示层与数据映射静态一致，**尚不是汽车案例MILP精确认证**。支持正常非电池信用，但当前RSP-C接口拒绝普通电池信用；不能外推到原始未调整企业网络。

## 3. 独立参数账与成本

`parametric_scenario_register.csv`独立于旧36项成本账/51条证据及真实NULL字段。分类ORIGINAL_CASE_DATA表示继承案例/冻结模型输入；例如冻结风险仍是压力测试，不因此成为实测事件。DERIVED_PHYSICAL_BOUND是条件性物理推导；INDUSTRY_PROXY不用于本次数值赋值；其余全为DESIGNED_SCENARIO。

令D=3003、H=14，参考K=ceil(D/H)=215，不叫真实一日需求或企业准备能力。专用S_pre=215，组件限额=(2150,1290,860)，C_pre/F_pre在0/108/215中做预注册OFAT；N≤S、P≤C、F≤F_pre、F≤P≤N。源库存界及完整风险后约束始终保留。D是服务上界，并非所有最优政策的库存上界；本pilot的N≤215来自明确研究配额，不能说成由D无条件证明的企业上限。

中心W22、S=C=F=215、B=215、α=1/4、β=1/10、节点/管道费用0、Full支持、Q总配额。α取0/1/4/1/2，β取0/1/10/1/5是事前简单分数，没有行业标杆含义。预算0、1、215/2、215、5805/20依零/一kit取得/半K/K/K份中心OEM费用构造；成本OFAT时**固定B**，不随α/β自动重新补钱。

唯一基础费用为`G0=N+αP+βF`；c_C=1、c_T=1+α、c_O=1+α+β仅用于终端参照，不再与流量增量费重复相加。P2另加`Σh_n H_n`；完整kit价不是单组件价，也不是USD或已校准资金预算。

节点C/T/O用相同0/1/220/1/110费用率，避免预设OEM贵或T1便宜。管道费用以(U,WIP,V)=(1/200,1/100,1/100)及其2倍做独立情景；20期上游暴露一次计10%基准，两个一期环节各1%，不是年息或真实付款。持有/机会费用不再另加采购本金；未知实际WACC/货权/付款仍NULL。Q下合法JIT使节点H可为0，必须如实接受。

QR仅在指定对照启用每期同样108Pack限额，来源ceil(K/2)，不是企业剩余能力或发运日历。各期都可开工/发运，不新增驻留/禁运/收货窗口。20/21/22单件路径边界与QR多数量吞吐边界分开解释；W23未必普遍是平台。

## 4. 实验设计M1—M5

**M1可达性**：9个条件（W19/20/21/22/23＋生产0/108＋运输0/108，其余中心），比较同账A/P0/P1；A的相同静态规格复用，不重复求解制造样本。记录服务上界差`V_A−V_B0`、G*、R1范围、A端点的Q可达性/JIT见证。相同预算不意味相同准备数量。A代表/极值见证可逐一查端点总量/窗口，但不能据一个可达见证宣称所有A最优解可形成；全集合未知时保留UNKNOWN。

**M2消融**：No-buffer、Cell-only、T1-only、OEM-only、Full五支持，只限制τ时端点，不删u/p/f及形成Pack必需的中间C/T。共用预算、全部准备资源、ALL55、完整后追索和两层目标。报告`V_Full−max(V_C,V_T,V_O)`与相对No-buffer改善。零增量是有效结果，不重选数据。

**M3风险匹配**：优化环境为L1+NR、L2+NR、L3+NR各19、ALL55。它们是事前设计的条件风险环境，不是企业预知具体将发生的情景。每个环境冻结一个经认证的费用层见证，固定其**所有PRE列（除服务Z）**，对55个原轨迹各求一次精确Q，共220评价任务；16个环境×评价集合单元复用同一220矩阵，不另算880次。必须逐场景求最大可服务值，不能从maximin解中任意的非最坏块服务数冒充Q。

四个来源政策仅是R1见证；若R1端点范围非单点，跨风险结论限于该见证，不能称整个最优集合的迁移效能。共享服务/费用时不任意宣称独特位置优势。另对每层S2，预注册SHORT/MEDIUM/LONG突变及MEDIUM渐进共12个NR+单轨迹优化条件，用于分开看持续/恢复；不在ALL55共同最坏包络中假装识别每个较弱风险的独立效应。

**M4经济机制**：有限OFAT预算/α/β/统一节点费/管道费；两项有明确物理意义的交互为α×β四个端点及W22/23×QR×节点收费控制。不是8因素全笛卡尔积。不使用新汽车服务结果调整网格。仅节点费Q下应允许不改变端点；管道费Q下可能只是重标有效线性单价。

**M5主模型选择**：中心同账A/P0/P1/P2_ZERO比较表示法；非零P2与其同费用静态A比较放松，P1/P2不同账的变化单列为费用扩展效果。规则见M5_model_selection_criteria.md，不预设正文必须用P1或P2。没有翻转、T1弱机制、静态A与B0等价均正常保留。

## 5. 评价与多重最优

每个优化先精确max最坏按期服务S*，再固定S*以相同G最小化取得C*，不使用epsilon。随后固定两层分别认证C/T/O六界以及N=C+T+O、P=T+O的四界，共12次常规优化；四个中心表示法任务另算R0六界。聚合N/P不可通过各坐标最小值相加冒充其最小值。

报告R1投影范围、固定N/P/O的量/形态/位置差异及轨迹暴露；C→T同时变化形态/位置，不声称全正交因果分解。只有有证据的最优集合强制差异才称配置切换；范围重叠、只见代表换位或N减少一律不足以证明位置优势。真实完整联合集通常未知。

三个预指定关键任务（中心A、中心P1、W22 QR节点收费P2）允许在两层固定后作小最优面检查。候选必须穷尽R1范围盒与必要资源/费用条件的交集；P1/A基础费用可用精确费用等式筛选，P2只能使用可靠必要费用界，不能凭经验排除。若**整个**候选集≤128，逐点认证可行或INFEASIBLE，才可声称完整R1联合集；超过128则不抽样，记录RANGE_ONLY/JOINT_UNKNOWN且0次探测。每关键任务上限128，总384，不能扩大上限或把边际范围当联合集。单点范围+已认证可行解可证明唯一端点，不证明唯一形成轨迹。

跨风险损失采用同模型、同固定准备`Q_NR(x)−Q_ω(x)`；与目标环境最佳保证的差为匹配遗憾，和总需求缺口`3003−Q_ω(x)`分开。报告全部worst tie set、服务辆数及占3003比例，不对最坏并列做字典序拆分。无随机抽样或独立网络，不能据场景标签数宣称统计泛化/显著性。

## 6. 分级任务与停止规则

Stage M0本轮仅静态完成。Stage M1预注册5个汽车结构smoke：NR的A/P0/P1/P2_ZERO及NR+三层最强长渐进的SCREEN4/P1；这是显式四轨迹子集，不冒称已证明与55场景同值。Stage M2为核心可达性/消融/风险匹配；Stage M3为经济敏感性/模型选择。阶段不等于实验M1—M5名称。各阶段在前阶段认证报告独立验收并明确授权后才可执行。

计划66个优化规格、220个固定见证单场景评价规格、3个有条件关键面规格，共289条任务记录。常规预计调用1,036次（含132两层、396位置界、264聚合界、24选定R0界、220固定评价），关键面最多384，合计最多1,420；这不是本轮已执行次数。所有本轮optimize/Gurobi import/env/model/API/ML calls均0。

任何身份变动、未精确最优、资源限制、非整数/物料/时间/成本残差、解析参考矛盾均停止。保留TIME_LIMIT/MEM_LIMIT/失败及已通过结果，不静默删困难场景，不调预算/风险/费用以制造位置优势，不自动提高时限/内存。不将探索参数选择当独立正式评价；正式论文实验须另冻结。

## 7. 尚未关闭的执行门

当前旧真实入口要求合成独立参考哈希且强制完整联合盒；N≤215盒有216³=10,077,696个端点，远超其1000限制，微型参考又拒绝真实案例。**不得传入伪造参考、关闭门或复用旧授权来运行本pilot。** 需要在独立机制命名空间开发/验收range-only+聚合界+固定准备评价+有条件关键面入口、完整汽车见证核验，以及新域最优界认证；原合成后端和全部结果保持原哈希。

旧固定政策累计递推在本小配额域有可重审的结构依据（原20/1/1、RSP-C和非电池见证、相同订单交期，C上界215远低于旧受审界）。但旧覆盖分配器忽略新C/F/W/QR/暴露约束，其 argmin/服务别名不直接作为B0最优证书。Q/P0可能保留低维精确覆盖，QR/P2可先对接同一后追索固定政策函数；均需新域证书和Direct交叉验证。先用Direct做正确性基准，无实测瓶颈不开发正式C&CG，不增加场景制造算法需求。

结论：协议设计冻结，汽车静态映射通过，实际执行准入仍BLOCK。真实企业经济/运营校准及正式论文实验继续BLOCK；本轮结束停止，等待人工审阅。完整17项状态见mechanism_pilot_decision.json。
""")
    text("M5_model_selection_criteria.md","""
# M5：主模型选择与最优集合证据规则

|比较|控制条件|准许解释|不准许解释|
|---|---|---|---|
|A vs P0/P1|同预算/费用/风险/追索/支持|V_A≥V_B0；准备限制可能阻止静态最优实现|B0必然服务更优；A等于真实可执行准备|
|P0 vs P1/Q|总配额、无每期速率、同基础费用、合法JIT|投影等价；用P0作正文紧凑表达、P1作形成见证可能更清楚|仅因P1变量更多而声称新的经济机制|
|P0 vs P1/QR|资源域不同|差异来自每期吞吐资源，需单列|把它称为同一模型的纯表示法比较|
|P1 vs P2_ZERO|全部新增费用明确0|服务/费用/端点集合应一致|强迫出现非零持有才算通过|
|P1/Q vs P2/Q节点费|所有节点允许合法JIT|可能只有时间见证改变，没有位置增量|删除JIT以产生持有成本|
|P2/Q管道费|H_U=20N,H_WIP=P,H_V=O|费用可合并为有效线性状态单价；参数化权衡|把单价重标当独立时间识别|
|P1/QR vs P2/QR|同有限速率域、增加明确费用|可能出现必要暴露，须分解数量/形态/位置|将所有服务减少都解释为位置切换|

正文主模型的预注册选择：若Q条件内P0/P1投影等价且时间成本仅线性重标，优先P0紧凑式+P1物理形成说明；若有限专用每期速率是经声明的研究对象，P1/QR可为物理主模型；P2只有在同物理域内产生经最优集合认证的额外费用/配置机制时，才支持条件性经济扩展。若只N下降而组成没有被强制改变，明确报告“数量/可负担性效应”，不称位置增量价值。选择适合研究问题的最小模型，不预设最复杂模型获胜。

固定S*和G*后认证C/T/O、N和P的范围。各位置边际界不等于联合集合，范围相交也不能证明集合相同。若仅N、P、O范围无法判定组成差异，判INCONCLUSIVE，不能拿单个代表替代。端点唯一不代表时间轨迹唯一；同服务不同费先由费用层区分，同服务同费保留多解。

只有三个事前指定关键面在候选完整集合≤128时逐点认证；否则range-only，不得为证明想要的切换而追加端点或扩大上限。若全局集合无法识别，则位置结论保持条件性。跨风险使用的单个费用最优见证仅产生见证层评价，不能为整个R1集合代言。

所有差异按精确整数服务/精确有理成本定义，不事后设5%或其他“强机制”阈值。预算不足、单位置与Full相同、T1弱、最坏风险固定、无排序翻转均为有效结果。C&CG、学习Agent均不作为预设贡献；需有新的不可化简结构或实际计算证据后另议。
""")
    sizes = "\n".join(f"|{s['label']}|{s['scenarios']}|{s['variables']:,}|{s['constraints']:,}|{s['nonzeros']:,}|{s['build_wall_seconds']:.3f}|" for s in shapes)
    text("computational_resource_plan.md",f"""
# 静态规模实测与后续计算资源计划

## 本轮实际测量（0求解器调用）

原Python3.12环境、CPU/内存环境与前轮相同，仅构造现有精确分数IR，不创建SDK Model。时间是单次完整规格构建wall，不含读XLSB、SDK映射、求解、模型导出或范围重复优化。测量不是性能比较或稳定时间上界。

|规格|风险数|整数变量|约束|矩阵非零系数|构建秒|
|---|---:|---:|---:|---:|---:|
{sizes}

每风险原后追索块为4,928整数列、2,920行、12,982非零。P0中心共同块4列/7行；P1/P2 W22共同块283列/229行；W23为295列/238行。最大实际静态规格271,335列、160,838行、715,047非零，50ms采样峰值Python RSS约{p['measured_static_peak_process_RSS_bytes']/2**20:.2f}MiB。此为同一进程连续构建的采样峰值，可能包含分配器保留；不能当单模型精确内存或Gurobi峰值。场景扩大是线性复制后追索，不能把冗余55块当作算法难度证据。

## 任务与优化次数

|阶段|优化规格|固定见证单场景评价|有条件关键面|最多optimize|
|---|---:|---:|---:|---:|
|M0 本轮|0实际优化；8个静态规格测量|0|0|0|
|Stage M1 后续|5|0|0|{p['maximum_calls_by_stage']['Stage_M1']}|
|Stage M2 后续|38|220|2|{p['maximum_calls_by_stage']['Stage_M2']}|
|Stage M3 后续|23|0|1|{p['maximum_calls_by_stage']['Stage_M3']}|
|计划合计|66|220|3|1,420上限|

每普通优化12调用=服务1+费用1+R1位置界6+R1的N/P界4；4中心规格另加R0六界，共24。固定见证评价220调用；三关键面合计0..384调用，仅候选全集≤128才执行。常规1,036、最高1,420；共有289条记录（含有条件3），不是289个独立实验单位。公共中心/相同A规格只算一次；16交叉风险单元复用220场景评价，不重复解880格。构建/求解复用时保留每任务身份，不把不同阶段的相同任务当重复样本。

30秒单次冻结限制之和为42,600秒=11小时50分，常规部分31,080秒=8小时38分；均仅为求解时间限制之和，不是预期耗时或包含构建/I/O的wall上限。前轮2,621次微型调用不能外推完整汽车MILP每次耗时。当前汽车求解runtime、NodeCount、Gap和峰值求解内存全部NULL。

## 拟执行资源与保护门（未授权）

SDK拟继续13.0.1、单worker、Threads1、Seed0、TimeLimit30、SoftMemLimit1GB、MemLimit2GB、两种Gap0及三容差1e-9，不自动提限。每次构建前拟要求OS可用RAM≥8GiB、可用磁盘≥2GiB，均为保守基础设施情景门，不是科学参数或充分保证。逐任务测Python RSS、可用RAM、日志/导出增长和solver Runtime；Gurobi内存限不约束整个Python进程。

只逐个模型构建/运行，保留原始规格、映射、逐阶段MPS、日志、完整见证、精确核验、上下界及SHA；不得常驻66个多场景模型。不写多份重复完整IR：共有实例数据按哈希复用，模型导出和阶段证据按身份保存。先跑5个Stage M1任务并独立验收实际资源；后续分级授权。若任一超时/内存/认证失败则停止并保留，不能自行压场景、删难例、增内存或改时间。静态构建成功仅给CONDITIONAL资源可行性。

## 算法路线

Phase22固定政策的整数放行-生产-运输-到期递推仍是候选证书，但必须审核新域非电池见证、库存界和全部订单。旧exact_cover的T/O分配没有新形成配额/速率/暴露成本，不能直接当B0最优求解器。Q可研究低维整数覆盖；QR/P2先保留Direct正确性基准与固定政策递推。没有汽车任务实测瓶颈就不开发C&CG，也不为C&CG增场景。当前合成执行入口依赖独立微型参考并强制全联合盒，必须新增独立范围/固定准备执行接口和汽车见证认证后才可运行。
""")
    write_json("execution_authorization.json",dict(execution_authorized=False,
        scope="MECHANISM_PILOT_PROTOCOL_DESIGN_ONLY",formal_solver_execution_authorized=False,
        existing_authorization_records_modified=False,task_specifications_sha256=p["frozen_task_specifications_sha256"],
        task_manifest_sha256=p["task_manifest_sha256"],source_network_sha256=facts["network_sha256"],
        risk_catalog_sha256=facts["risk_catalog_sha256"],original_backend_code_sha256=backend_code_identity(),
        case_adapter_sha256=sha(ROOT / "src/prefab_b0_mechanism/case_adapter.py")))
    # Run the old tests and the new data/interface checks in a fresh no-SDK process.
    run = subprocess.run([sys.executable,"-B","-m","pytest","-p","no:cacheprovider","-q",
        "tests/test_b0_parametric.py","tests/test_b0_backend.py","tests/test_b0_mechanism_adapter.py"],
        cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace")
    text("solver_free_test_results.txt",run.stdout+run.stderr)
    assert run.returncode == 0 and "189 passed" in run.stdout,run.stdout+run.stderr
    protected = read_csv(OUT / "protected_input_sha256.csv")
    assert len(protected) == 17605
    for r in protected:
        assert sha(Path(r["path"])) == r["sha256"],r["path"]
    status = subprocess.check_output(["git","status","--short"],cwd=ROOT,text=True,encoding="utf-8")
    text("workspace_status_after.txt",status)
    before = (OUT / "workspace_status_before.txt").read_text(encoding="utf-8")
    assert sorted(l for l in status.splitlines() if not l.startswith("??")) == sorted(l for l in before.splitlines() if not l.startswith("??"))
    assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip() == load("baseline_verification.json")["HEAD"]
    assert backend_code_identity() == p["old_backend_code_sha256"]
    assert "gurobipy" not in sys.modules and "prefab_v25.model" not in sys.modules
    decision = dict(
        SYNTHETIC_BASELINE_INTEGRITY="PASS_RECHECKED_19_2_76_2621_AND_11802_PROTECTION_CHAIN",
        AUTOMOTIVE_CASE_MAPPING_VALIDITY="PASS_FROZEN_RSP_C_3003_BEV_28_GROUPS;715_NOT_FORMAL_BASELINE",
        CASE_ADAPTER_READINESS="PASS_SOLVER_NEUTRAL_CASE_SPECIFICATION_AND_TESTS",
        ORIGINAL_RECOURSE_PRESERVATION="CONDITIONAL_DATA_AND_STATIC_BLOCK_IDENTITY_PASS;AUTOMOTIVE_NUMERIC_CERTIFICATION_PENDING",
        PARAMETRIC_SCENARIO_VALIDITY="PASS_EXPLICIT_DESIGNED_SCENARIOS;REAL_ENTERPRISE_NULLS_UNCHANGED",
        M1_REACHABILITY_READINESS="CONDITIONAL_DESIGN_FROZEN;CASE_EXECUTION_GATE_NOT_CLOSED",
        M2_BUFFER_ABLATION_READINESS="CONDITIONAL_TERMINAL_ONLY_ABLATIONS_VERIFIED_STATICALLY",
        M3_RISK_MATCHING_READINESS="CONDITIONAL_FROZEN_RISKS_AND_FIXED_WITNESS_DESIGN;R1_TIE_SCOPE_LIMITED",
        M4_ECONOMIC_SENSITIVITY_READINESS="CONDITIONAL_NORMALIZED_SCENARIOS;NO_CALIBRATED_ENTERPRISE_COSTS",
        M5_MODEL_SELECTION_READINESS="CONDITIONAL_PREREGISTERED_SET_BASED_RULES;NO_OUTCOME_YET",
        COMPUTATIONAL_RESOURCE_FEASIBILITY="CONDITIONAL_STATIC_CONSTRUCTION_MEASURED;CASE_SOLVER_RUNTIME_MEMORY_UNKNOWN",
        MECHANISM_PILOT_PROTOCOL_FROZEN="PASS_DESIGN_ONLY_VERSION_0_1",
        MECHANISM_PILOT_EXECUTION_READINESS="BLOCK_NEW_CASE_EXECUTION_INTERFACE_AND_CERTIFICATION_REQUIRED",
        REAL_CASE_ECONOMIC_CALIBRATION="BLOCK",REAL_CASE_OPERATIONAL_CALIBRATION="BLOCK",
        FORMAL_PAPER_EXPERIMENT_READINESS="BLOCK",SOLVER_EXECUTION_AUTHORIZED=False,
        previous_synthetic_counts=dict(instances=19,trajectories=2,models=76,optimize=2621),
        previous_protected_file_count=11802,current_protected_file_count=17605,protected_hash_changes=0,
        current_case_BEVs=3003,current_case_groups=28,frozen_manifest_entries=915,frozen_risk_profiles=55,
        frozen_factor_vector_identities=55,shared_full_risk_pool_is_new_explicit_design_not_old_run=True,
        new_solver_free_tests=26,original_solver_free_tests=163,total_solver_free_tests_passed=189,
        current_static_specification_measurements=8,planned_optimization_tasks=66,planned_fixed_evaluations=220,
        planned_conditional_joint_set_diagnostics=3,planned_total_task_records=289,
        planned_routine_optimizer_calls=1036,planned_maximum_optimize_calls=1420,
        actual_current_gurobi_imports=0,actual_current_gurobi_environment_initializations=0,
        actual_current_gurobi_models=0,actual_current_gurobi_API_calls=0,actual_current_optimize_calls=0,
        actual_current_ML_fits=0,actual_current_formal_experiments=0,formal_model_modifications=0,
        original_data_modifications=0,uncertainty_modifications=0,L1_L2_L3_modifications=0,
        CCG_modifications=0,synthetic_result_modifications=0,prior_authorization_modifications=0,auto_PR_merge=False,
        execution_blockers=p["execution_blockers"],stop_state="FROZEN_DESIGN_AWAITING_HUMAN_REVIEW;NO_AUTOMATIC_PILOT_START")
    write_json("mechanism_pilot_decision.json",decision)
    required = ["mechanism_pilot_protocol.md","automotive_case_mapping.csv","parametric_scenario_register.csv",
        "preparation_resource_bounds.csv","M1_reachability_design.csv","M2_buffer_ablation_design.csv",
        "M3_cross_risk_evaluation_design.csv","M4_economic_sensitivity_design.csv","M5_model_selection_criteria.md",
        "pilot_task_manifest.csv","computational_resource_plan.md","mechanism_pilot_decision.json"]
    assert all((OUT / n).is_file() for n in required)
    write_json("final_integrity_audit.json",dict(required_outputs=len(required),protected_files_verified=len(protected),
        protected_hash_changes=0,test_passes=189,task_manifest_sha256=sha(OUT / "pilot_task_manifest.csv"),
        original_backend_code_sha256=backend_code_identity(),source_adapter_sha256=sha(ROOT / "src/prefab_b0_mechanism/case_adapter.py"),
        authorization=False,Gurobi_imports=0,optimize_calls=0,ML_fits=0))
    files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "sha256_manifest.csv")
    files += sorted((ROOT / "src/prefab_b0_mechanism").glob("*.py"))
    files.append(ROOT / "tests/test_b0_mechanism_adapter.py")
    csv_out("sha256_manifest.csv",[dict(path=f.relative_to(ROOT).as_posix(),sha256=sha(f)) for f in files])
    print(json.dumps(decision,ensure_ascii=False))


if __name__ == "__main__":
    main()

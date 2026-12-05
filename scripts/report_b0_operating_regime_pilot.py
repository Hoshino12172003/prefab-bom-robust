"""Read existing exact certificates and write the new research dossier; no solver."""
import csv,gzip,json,sys,re,subprocess
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from prefab_b0_mechanism.case_adapter import identity
from prefab_b0_mechanism.execution.storage import atomic_json,digest
A=ROOT/'docs/phase22_b0_operating_regime_pilot';B=ROOT/'docs/phase22_b0_structural_properties';C=ROOT/'docs/phase22_b0_parametric_research_strategy';D=ROOT/'docs/phase22_b0_research_route_review'
REQUEST=Path('<USER_HOME>/.codex/attachments/427ad86b-607b-4143-b750-be82ff209d76/已粘贴的文本.txt')


def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def gz(path):
    with gzip.open(path,'rt',encoding='utf-8') as stream:return json.load(stream)
def rows(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))
def table(folder,name,data,fields=None):
    fields=fields or list(dict.fromkeys(k for r in data for k in r))
    with (folder/name).open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=fields);w.writeheader();w.writerows(data)
def text(folder,name,value):(folder/name).write_text(value,encoding='utf-8')
def q(result):return F(result['service_scaled'],result['service_scale'])
def expense(result):return F(result['cost_scaled'],result['cost_scale'])
def result(run,tid):
    e=load(Path(run)/(tid+'.checkpoint.json'));p=e['payload'];assert e['sha256']==identity(p) and p['status']=='CERTIFIED'
    for path,h in p['artifact_sha256'].items():assert digest(path)==h,path
    return load(p['result_file'])


def theory():
    text(B,'P0_P1_projection_proof.md',r'''# P0/P1精确投影：限定命题T1

定义n=c+t+o、p=t+o、f=o。固定W、完整组件b=(10,6,4)、专用资源S,C,F、组件配额S_i、终端支持、预算B。假设：(H1)整数数量且一套完整组件产出一Pack；(H2)单一20/1/1路径；(H3)准备起点零专用库存，所有作业在[-W,0]内完成；(H4)自由启动、仅总配额，无逐期限制/日历/共享正常占用；(H5)风险前节点无限准备库容；(H6)揭示时所有管道为0且OEM于0可用；(H7)准备成本为n+alpha*p+beta*f，alpha,beta>=0；(H8)后续网络、背景、风险全部相同，风险后只读c,t,o；(H9)供应只能在-W及之后启动，不存在提前释放/其他可绕行路径。

P0集合为非负整数(c,t,o)，满足n<=S，b_i*n<=S_i，p<=C，f<=F，支持约束及n+alpha*p+beta*f<=B；W<20则n=0，W<21则p=0，W<22则f=0。

必要性：逐期平衡求和，终端零在途给sum(u)=n、sum(p_s)=p、sum(f_s)=f；总量和逐组件约束即P0约束。任一单位C至少20期，T至少21期，O至少22期，故时间零化条件必要；成本相同，预算保留。不是从9组数值相等推出。

充分性（逐单位构造，允许同一时期先收后用）：C分支u[-20]=c，于0到达；T分支u[-21]=t，于-1到达，p[-1]=t，于0完成；O分支u[-22]=o，于-2到达，p[-2]=o，于-1完成，f[-1]=o，于0到达/可用。若分支数量>0，P0相应窗口条件保证启动不早于-W。重叠事件按量相加。每一状态非负，所有数量与配额相等，无跨揭示管道；逐组件库存=b_i*C_s。该JIT见证存在，不能人为删除。因此F0=proj_(c,t,o) F1。

成本和追索：P1流成本=n+alpha*p+beta*f，恰为P0成本。给定相同终端，正式direct.build_direct的所有post行、变量、背景和目标同构；同一L1 K_s=floor(a_s*c)，所以Q0(x,omega)=Q1(x,omega)。共享一个PRE块给非预见性；终端服务—费用词典序最优值和最优终端集合相同。时间和追索轨迹不必唯一。

结论：PROVED_UNDER_STATED_ASSUMPTIONS，适用于当前Q总配额、零时间成本的研究域。代码对应src/prefab_b0_parametric/direct.py:build_direct（pre_total/pre_balance/pre_terminal/pre_no_cross/pre_window/pre_budget）；preparation.py:jit_plan,replay,aggregate_feasible；schema.py:Preparation。原9对结果仅是实现验证。不是新的通用网络流投影定理；文献原创性单独待查。
''')
    text(B,'aggregation_counterexamples.md',r'''# 聚合适用边界与反例

CE1逐期限制：W21，S=C=2、F=0，纯T=2，生产率每期1。20期入料最早-1到达；只有-1能启动并于0完成，只能加工1。忽略生产率的P0允许2，P1拒绝。现有P0接口主动拒绝rate不为NULL，故是扩展域反例，不是当前实现错误。

CE2机会日历：W22、纯OEM=1，但合法运输发运只有-2时刻；最早Pack于-1完成，不能赶上。仅用22期阈值错误。无证据不把此合成日历加到当前案例。

CE3终端不充分：允许一件Pack在0发运、1到达；终端c=t=o=0的该政策与完全无物料政策相同投影，但1期OEM可用量不同。若允许跨揭示管道，必须加管道状态。现模型pre_no_cross明确排除该情况，故当前终端压缩有效。

CE4成本不一致：纯C=1，获取运输暴露U=20；若U资金费h_U=1/100，P1/P2成本=1.2，原P0成本=1。预算1时可行性不同。这只反驳未调整费用的原P0，不反驳可改系数的成本聚合。

细化T2：在T1自由时间假设、所有节点费非负且按期末库存计量、所有作业揭示前完成时，任何轨迹H_U=20*n、H_WIP=p、H_V=f；双计数各单位在其固定管道中占用的期数即证明。规范JIT使H_C=H_T=H_O=0，故最小时间成本可精确聚合为(1+20h_U)n+(alpha+h_WIP)p+(beta+h_V)f。相应重定义预算系数才有成本等价。现原P0不接受charges，本轮只证明不改正式代码。因而“只要非零管道成本就必须完整时间模型”也不成立。

固定更早获取、机会日历、跨期共享能力、负费用、年龄/质量依赖或不能同刻收用时，上述最小节点暴露0可能失效，应保留P1/P2或更丰富状态。不同提前期本身不必破坏所有聚合，但本20/21/22构造不再直接适用；正常库存本身也不必破坏投影，取决于是否改变准备可行域与状态充分性。

CE5“库存越多绝对损失越小”：简化单链NR Q=min(n,10)，风险Q=min(n,5)。n从5到8，受扰服务保持5、绝对损失从0增3。不能将暴露增加解释为保护效果下降。

CE6增加物料不保证激活：F=1，P_NR=10，P_risk=5，D>=1，则M从1增至100，二者服务均1。紧绑定也不证明风险损失：M=5，P_risk=5、P_NR=10，同为5。

离散整数政策的暴露集合无需凸；即便嵌入连续空间，整数点中点也可能不在可行域。本轮不假定相对整数域上的路径连通性、连续阈值或严格单调性。无求解器枚举测试见tests/test_b0_operating_regime.py，均标记SYNTHETIC_VERIFICATION_ONLY。
''')
    text(B,'conditional_joint_value_theory.md',r'''# 条件性联合价值：T3—T5

T3弱支配（PROVED）：共同运营环境、预算、资源、风险及目标下，若各纯状态可行域包含于Full，则V_F>=max(V_C,V_T,V_O)。证：将各纯状态最优可行准备与所有风险追索作为Full候选，最大值不减。不涉及成本加权，不要求风险排序改变。基础包含性质不宣称原创。

T4证书夹逼（VALID_BOUND）：若可行混合政策给鲁棒服务下界L，三个纯状态分别具有对其整个可行域有效上界U_i，则Delta_joint>=L-max_i U_i。当L>max U_i即严格联合价值充分条件。反过来，Delta_joint>0要求不存在任何纯状态达到V_F（假定最优值取得）。固定边际效率不是正式鲁棒BOM模型的必要条件。

历史正式模型实例：B215、W22、S215、C108、F215、同ALL55。已认证Full最优148。Cell-only因p=t+o=0而C限额冗余，逐行删除恒真pre_quota_production及事件p=0条件后与原Cell-only相同投影/成本/追索，故精确V_C=104；T/O服务不超过Pack数且Pack形成<=108，故V_T,V_O<=108。因此历史Delta>=40是有效界，不是事先精确40。新任务逐纯状态完成独立精确认证后，才更新精确差值。

T5简化连续双状态（PROVED_UNDER_STATED_ASSUMPTIONS）：max eta_C*c+eta_T*t，c_C*c+c_T*t<=B，t<=K，c_C,c_T,B>0，K>=0，c,t非负连续，无其他资源/风险，eta_T/c_T>eta_C/c_C>0。交换一单位预算由C到T改善服务，故t*=min(K,B/c_T)，c*=(B-c_T*t*)/c_C。若0<K<B/c_T，混合同时优于纯C和受K约束纯T，因为高效率T被先用完且剩余预算购买正效率C。若端点、效率相等/反转或整数剩余不足，则严格混合结论可能不成立。

枚举反例：B10、c_C1、c_T2、eta_C1、eta_T3、整数政策，K=0..5时Delta=[0,1,2,3,2,0]。联合增益不随准备能力单调。正式多期Q(x,omega)含整数、齐套、截止期及min风险，不未经证明移植常数效率线性模型。

适用文献：多级库存—备用能力的互补与替代已有Lücker等2021；本文可保留的是当前形成资源约束下的可认证严格增益与反例，不声称一般互补理论首创。新数值证书见运营目录conditional_joint_value_certificate.md。
''')
    text(B,'preparation_capacity_complementarity.md',r'''# 准备能力与缓冲状态

自由总配额投影给n<=S、p=t+o<=C、f=o<=F；因此纯OEM形成上界min(S,C,F, floor(B/(1+alpha+beta)))（W>=22）。min(C,F)在简单纯OEM数量模型具有交叉能力互补：只有另一种资源足够时，增加一项资源才转化为额外OEM库存。证明直接按C<=F和C>F两区间取差分；不将其推广为完整鲁棒服务的全局超模性。

当高保障效率Pack受C限额而正值Cell仍可购买时，可出现资源受限互补。T5和实际C108证书分别属于简化理论和正式实例证据。原中心C215条件Delta=0仍保留；不预设效率在所有风险/运营环境恒定，不声称增加C总会增加联合增益。W<21时T/O归零，W21仅T可形成，W22允许OEM；这些是路径最短时间，不是企业准备日数。

DR仅增加C/F但保持S=B=215时，n<=215已限制p/f<=215，原C/F215冗余；不能期待此类扩展增加物料或必然激活风险。扩大S必须明确属于专用准备资源变化，并与正常运营供给分账。
''')
    text(B,'risk_masking_conditions.md',r'''# 风险非激活与遮蔽：T6—T8

以下Y是消去风险确定辅助列后的可比运营流可行域；本轮匹配L2/L3无须改变K即可直接比较。固定完整准备x、运营a、单风险omega；恢复只放宽对应资源时Y_risk⊆Y_restored，最大服务Q_risk<=Q_restored，D_l>=0（PROVED）。若存在一个恢复环境的最优追索，在原风险下仍可行，则D_l=0；反之在最优值均取得时，D_l=0意味着存在共同最优见证。因此D_l>0当且仅当恢复最优集合与风险可行域不相交。单一返回见证紧绑定不是这一条件。

物料割：D0电池无普通库存/在途/外部信用，一Pack/BEV，c+t+o=N，则任一情景Q<=N。有限B且基础取得费1给N<=floor(B)，再结合S配额。正常后续弧每期294，而D0 N<=215，使单时期电池弧正常容量在该物料域冗余；这不证明受扰容量永远冗余，也不保证所有政策在所有截止期均交付N。

可认证无损失充分条件：风险环境中找到精确可行见证，其服务达到已认证匹配NR最优上界，即D_l=0；可结合逐期容量向量支配延伸到更弱同层轨迹。本轮不凭累计损失相同判断等效。

简化单链（非正式多期式）：Q=min(D,M,P,F)。仅加工降至P'<P，则损失>0当且仅当P'<min(D,M,P,F)；材料M<=P'为非激活充分条件，增加M越过阈值且其他项不紧时才激活。证明两个min直接比较。多期正式模型需考虑截止期切割，不能将min(M,P,F)/D当精确服务率。

正式实例采用匹配NR/风险精确值差作为因果数学证据；历史DIAG额外2791套组件绕过保护预算和L1锁定，本轮合法DB/DR保护Cell仍按其完整xC接受L1累计放行。L2/L3中release=1可能给相同服务值，但不构成两类政策的身份等价或经济等价。

关于阈值：只在固定政策/运营/开始/持续/恢复、逐期能力嵌套时，严重度增加使Q不增。历史Cell-L2和T1-L3的首次有损严重度只定位于(15/16,31/32]；最大无损整数持续期只定位于[10,12]。OEM14期无损只是右删失>=14；不得认定无穷耐受。反例和边界见aggregation_counterexamples.md。
''')
    text(B,'risk_dominance_analysis.md',r'''# 风险主导关系的三个层级：T9

若U0=U_NR∪U_L1∪U_L2∪U_L3为实际完整分区，则对固定x，V(x)=min_l min_(omega∈U_l)Q(x,omega)；NR也在分区中，不能漏掉。若有组合风险，必须另外纳入，当前55为NR1+每族18，无新组合/Gamma。

充分的全域风险支配：对于相同正常网络、时间、目标和任意相关可行x，若Y(x,omega_a)⊆Y(x,omega_b)，则Q_a(x)<=Q_b(x)。同L2或L3逐期factor_a<=factor_b且其他因素相同直接保证。L1可比较累计a_s：采用同派工/运输/服务，令K'_s=floor(a'_s*c)>=K_s，并相应增加组件库存b_i(K'_s-K_s)；锁定加可用总库存不变，locked_bound仍成立，故更早放行不损可行性。须保持原锁定/库存约束和同一x。

L1上述比较使用消去确定K/组件库存辅助列后的可行派工映射，不是含不同K等式的原始全变量向量集合字面包含。

跨不同风险层通常无逐行集合包含：已认证完全中断下Cell同时暴露、T1对L2不暴露但L3暴露、OEM均不暴露；不能仅凭此给出全可行域固定跨层全序。有限已测试政策的排序不是支配定理。当前扩展域的原U0 L2/L3严格排序反例另见risk_order_reversal_certificate.md；该反例用于否定全域排序，而非证明另一个全域排序。

原T1/OEM/Full已认证条件：每情景鲁棒可行见证服务下界等于匹配NR上界，故该政策55条全部并列。仅这些具体政策及环境成立。Cell/Mixed的完整L1最坏身份未补齐；本轮不执行Batch3完整矩阵、不以一条返回追索当单场景Q。
''')
    text(B,'structural_properties_report.md','''# 数学结构研究总览

Detected axes: task_type=optimization; evidence_type=ablation/reproducibility; failure_mode=overclaimed-results/unfair-comparison; stage=audit。

T1在明确自由时间/总配额/零跨揭示管道条件下证明P0/P1的可行投影、基础成本及追索等价。T2进一步说明固定提前期、非负费用、自由JIT时管道暴露可聚合且节点最小暴露为0；不是任何P2费用都强迫完整时间模型。T3为基础弱支配，T4为可行混合下界对纯状态上界的严格增益证书，T5是简化连续效率模型的严格混合条件。T6—T8给出匹配风险非负损失、最优集合交集的非激活充要刻画、条件性物料遮蔽边界。T9区分逐政策风险排序与全域逐行支配。

全部证明、反例、代码对应及适用假设见各专题文件。没有将9个数值对照升级为一般定理，没有以数学可写代替模型或协议验收；一般投影、库存前置及库存—备用能力互补属于已有方法论。当前可保留的是具体形成可行域、可重构性与正式实例可认证界，不宣称原创理论已获证明。
''')


def literature():
    prior=rows(ROOT/'docs/phase22_b0_risk_exposure_pilot/literature_source_register.csv')
    data=[dict(source_id=r['source_id'],title=r['title'],year=r['year'],DOI=r['DOI'],URL=r['URL'],verification=r['verified_scope'],structural_overlap=r['supported_concept'],novelty_limit=r['transfer_limitation'],current_access='PRIOR_PRIMARY_SOURCE_AUDIT_REUSED') for r in prior]
    for r in data:
        if r['source_id']=='LIT04':r.update(URL='https://onlinelibrary.wiley.com/doi/10.1111/poms.13286',verification='PUBLISHER_ABSTRACT_VERIFIED_THIS_ROUND;AUTHOR_FULL_TEXT_ACCESS_DENIED',structural_overlap='Serial product transformation;RMI/reserve-capacity substitutes and adjacent-stage complements',novelty_limit='Generic inventory-capacity complementarity and downstream buffering are prior art;do not claim theorem-by-theorem difference without full text',current_access='Wiley abstract retrieved2026-12-03;2020 online,2021 issue;authorPDF Anubis denied')
    data.extend([dict(source_id='NEW11',title='Managing Multitier Inventory Networks with Expediting Under Normal and Disrupted Modes',year=2026,DOI='10.1287/msom.2023.0249',URL='https://pubsonline.informs.org/doi/10.1287/msom.2023.0249',verification='PUBLISHER_ABSTRACT_AND_MODEL_SECTIONS_VERIFIED',structural_overlap='Inventory centralization/decentralization interacts with disruption and expedited delivery',novelty_limit='General position-dependent disruption value is not new;distribution model differs from this component-conversion preparation case',current_access='2026-12-03;Zhao/Birge/DeValve/Inman;MSOM28(6)1804-1822'),dict(source_id='NEW12',title='A data-driven approach for strategic inventory placement in multi-echelon supply networks',year=2026,DOI='10.1016/j.ejor.2025.06.022',URL='https://www.sciencedirect.com/science/article/pii/S0377221725004941',verification='PUBLISHER_SEARCH_ABSTRACT_VERIFIED;DIRECT_OPEN_FAILED',structural_overlap='Multi-period multi-echelon inventory sizing/placement in acyclic networks;MILP and Benders',novelty_limit='General strategic inventory placement,real-network numerical evaluation and MILP are not novel;no unverified equivalence-theorem comparison',current_access='2026-12-03;Svoboda/Minner;online2025,issue2026 328(2)446-459')])
    table(B,'structural_literature_comparison.csv',data)
    text(B,'literature_access_and_search.md','''# 定向查新范围

检索2026-12-03：multi-stage disruption mitigation inventory; product transformation; reserve capacity complementarity; time-expanded network projection; 2024—2026 multiechelon strategic inventory placement。优先原出版者；不做广泛新闻收集。旧文献原核验范围复用，当前补充两项2026期刊工作。Lücker2021现可读Wiley摘要，较旧“仅元数据”访问状态得到改善；作者PDF仍被Anubis拒绝，未虚构完整定理核验。

先行关系特别重要：Lücker等已研究多阶段转换中的库存与备用能力互补/替代；本轮不能把一般互补命题包装为新发现。[原出版者](https://onlinelibrary.wiley.com/doi/10.1111/poms.13286)。2026 Zhao等给出中断/加急环境的库存集中与分散策略，故“位置价值依赖环境”本身也不是新贡献。[原出版者](https://pubsonline.informs.org/doi/10.1287/msom.2023.0249)。2026 Svoboda/Minner的通用网络战略库存研究在出版者检索摘要中核验，直开失败，未据标题宣称其证明或未证明本轮投影性质。[原出版者](https://www.sciencedirect.com/science/article/pii/S0377221725004941)。

这些是目标明确的相邻文献核验，不是穷尽综述；未发现完全同式工作不等于证明原创优先权。除访问已公开原文外未下载既有数据，不改变现实成本/事件证据缺失记录。
''')


def strategy(facts):
    records=[]
    def parameter(key,symbol,meaning,unit,value,category,reference,derivation='',assumption='',actual=None):
        records.append(dict(parameter_id=key,mathematical_symbol=symbol,business_meaning=meaning,unit=unit,model_location='schema.Preparation/Costs;direct.build_direct;phase22.load_phase22',value_or_range=value,source_category=category,source_reference=reference,derivation=derivation,assumption=assumption,scope='REAL_CASE_INFORMED_PARAMETRIC_STUDY',validation_status='STRUCTURE_HASH_VERIFIED' if category.startswith('SOURCE') else 'EXPLICIT_DESIGN_OR_BOUND' if category!='UNKNOWN' else 'UNKNOWN',real_case_observed_value=actual))
    source='2020_dataset_OfAutomotiveProductionNetwork.xlsb SHA256='+facts['source_sha256']
    parameter('D','D','All BEV order quantity','BEV',3003,'SOURCE_CASE_DATA',source+';demands+BOM','sum 28 group sizes',actual=3003)
    parameter('GROUPS','|G|','Equivalent BEV order groups','group',28,'DERIVED_CASE_PARAMETER','source.compile_network/aggregate','same due,node,BOM,weight')
    for k,b in enumerate((10,6,4),1):parameter('BOM'+str(k),'b_'+str(k),'Component consumption per Pack','component/Pack',b,'SOURCE_CASE_DATA',source+';BOM+operations',actual=b)
    for k,v in [('UPSTREAM_LEAD',20),('PRODUCTION_LEAD',1),('TRANSPORT_LEAD',1)]:parameter(k,'l_'+k,'Path stage lead','source period',v,'SOURCE_CASE_DATA',source+';arcs',actual=v)
    parameter('POST_PERIODS','T','Risk-after horizon','source period','61..74','SOURCE_CASE_DATA','source.compile_network;capacity_at_arc;demands',actual='61..74')
    parameter('INITIAL_TIME','t0','Raw initial inventory timestamp','source period',60,'SOURCE_CASE_DATA',source+';initial_inventories.period_t',actual=60)
    parameter('TAU','tau','Risk reveal boundary anchored at raw initial time','source period',60,'DESIGNED_EXPERIMENTAL_FACTOR','Frozen risk model anchored toinitial_inventories.period_t','tau=t0','Risk revelation at this boundary is research semantics,not observed disruption time')
    parameter('PERIOD_DAYS','delta','Calendar days per model period','days/period',None,'UNKNOWN','Raw sheets lack period-calendar conversion')
    parameter('ORDER_RELEASE','r_g','Observed order release timestamps','source period',None,'UNKNOWN','demands lacks release column')
    parameter('PRE_COMPLETED','d_pre','Observed pre-reveal fulfilled orders','BEV',None,'UNKNOWN','Raw due dates are not completion observations')
    for key in ('RAW_INITIAL','RAW_PIPELINE','RAW_EXTERNAL_ELIGIBILITY'):parameter(key,key.lower(),'Raw normal source record, preserved separately','mixed source units','see normal_supply_source_audit.csv','SOURCE_CASE_DATA',source+';initial_inventories/initial_flows/nodes_inflow',assumption='Raw credits not automatically admissible to D0;eligibility has no volume')
    parameter('D0_NORMAL_CREDIT','M_normal','Admitted ordinary battery credits','kit/Pack',0,'DESIGNED_EXPERIMENTAL_FACTOR','phase22.load_phase22;Phase20 RSP-C audit',assumption='Zero is subsystem boundary,not observed enterprise supply')
    parameter('NONBATTERY_BACKGROUND','a_nonbat','Original nonbattery inventory/pipeline/external eligibility','per raw item','preserved','SOURCE_CASE_DATA','phase22.load_phase22;case_adapter')
    parameter('W','W','Dedicated preparation window','source period','19,20,21,22,23','DESIGNED_EXPERIMENTAL_FACTOR','actual20/1/1 path','20/21/22 reachability thresholds','No fixed calendar;current pilot W22')
    for key,value,unit in [('S_pre',215,'complete kit'),('C_pre',215,'Pack'),('F_pre',215,'Pack'),('C_pre_low',108,'Pack')]:parameter(key,key,'Dedicated preparation quota',unit,value,'DESIGNED_EXPERIMENTAL_FACTOR','original frozen pilot config',assumption='Not actual spare production/transport/supply')
    parameter('B_D0','B','Normalized preparation expenditure ceiling','kit reference value',215,'DESIGNED_EXPERIMENTAL_FACTOR','original frozen config',assumption='Not dollars or observed company budget')
    parameter('alpha','alpha','Incremental preparation processing price','reference/Pack','1/4','DESIGNED_EXPERIMENTAL_FACTOR','frozen Costs and cashflow ledger',assumption='No direct-case calibration')
    parameter('beta','beta','Incremental preparation shipment price','reference/Pack','1/10','DESIGNED_EXPERIMENTAL_FACTOR','frozen Costs and cashflow ledger',assumption='No direct-case calibration')
    parameter('DB_B_T','B_T(215)','Boundary budget for 215 prepared T1 Packs','reference value','1075/4','DESIGNED_EXPERIMENTAL_FACTOR','n+alpha*p+beta*f','215*(1+1/4)','Derived from designed coefficients,not observed cost')
    parameter('DB_B_O','B_O(215)','Budget sufficient for all D0 physical pure states','reference value','1161/4','DESIGNED_EXPERIMENTAL_FACTOR','n+alpha*p+beta*f','215*(1+1/4+1/10)','All pure215 states fit;single-state maxima not simultaneously additive')
    parameter('EXPANDED_S_C_F','S=C=F=D','Demand-referenced dedicated envelope','kit/Pack',3003,'DESIGNED_EXPERIMENTAL_FACTOR','D=3003;frozen design','D','Not global physical upper bound or proof of resource sufficiency against L1')
    parameter('EXPANDED_B','B=(1+a+b)D','Common expenditure ceiling for three equal-material states','reference value','81081/20','DESIGNED_EXPERIMENTAL_FACTOR','full10/6/4 kit and frozen alpha/beta','27*3003/20','Still designed economic environment')
    for k in ('C','T','O','U','WIP','V'):parameter('holding_'+k,'h_'+k,'Node or pipeline time price','reference/(unit*period)',0,'DESIGNED_EXPERIMENTAL_FACTOR','current h_node=0,pipeline_scale=0','', 'Actual value remains NULL;future nonnegative factors separately frozen')
    for key in ('REAL_COST','REAL_BUDGET','REAL_SPARE_PROD','REAL_SPARE_TRANS','EVENT_PROBABILITY','TRUE_RECOVERY'):parameter(key,key.lower(),'Empirical calibration not supplied','UNKNOWN',None,'UNKNOWN','prior economic/operating/risk evidence gaps')
    parameter('NORMAL_P_F','P_t,F_t','Source normal per-period battery arc capacity','Pack/period',294,'SOURCE_CASE_DATA',source+';capacity_at_arc',actual=294)
    parameter('SOURCE_UPSTREAM_CALENDAR','A_t','Source upstream arc capacity','component flow/period','2058 at67,74;0 others','SOURCE_CASE_DATA',source+';capacity_at_arc','Arrival=dispatch+20','Not a known supply quantity')
    parameter('U0','Omega0','Frozen risk factor trajectories','dimensionless factor','55:NR1+L1/L2/L3 each18','DESIGNED_EXPERIMENTAL_FACTOR','formal_managerial_scenario_grid.csv',assumption='Stress scenario grid,not empirical frequency distribution')
    parameter('U_PARAM','Omega_param','Future transparent factorial risk design','factor/period','candidate only','DESIGNED_EXPERIMENTAL_FACTOR','parametric_risk_design.md',assumption='Not implemented or optimized this round')
    table(C,'parameter_provenance_register.csv',records)
    envs=[dict(environment_id='D0',normal_supply='RSP_C_ZERO',S=215,C=215,F=215,B='215',W=22,risk='U0',category='DESIGNED_EXPERIMENTAL_FACTOR',actual_execution='HISTORICAL_REUSE_ONLY'),dict(environment_id='D0_C108',normal_supply='RSP_C_ZERO',S=215,C=108,F=215,B='215',W=22,risk='U0',category='DESIGNED_EXPERIMENTAL_FACTOR',actual_execution='3_NEW_EXACT_SINGLE_STATE_TASKS')]
    for pid,definition in load(A/'frozen_design.json').items():envs.append(dict(environment_id=definition['environment_id'],policy=pid,normal_supply='RSP_C_ZERO',**{k:definition['config'][k] for k in ('S','C','F','B','W')},risk='U0_NR_L2_L3_REPRESENTATIVES',category='DESIGNED_EXPERIMENTAL_FACTOR',actual_execution='FIXED_POLICY;NOT_ENVIRONMENT_OPTIMUM'))
    envs.extend([dict(environment_id='DR_C_F_ONLY',normal_supply='RSP_C_ZERO',S=215,C=3003,F=3003,B='215',W=22,risk='U0',category='DESIGNED_EXPERIMENTAL_FACTOR',actual_execution='NOT_EXECUTED_REDUNDANT_QUOTAS_BY_N_BOUND'),dict(environment_id='DIAG_R1',normal_supply='2791 free kits atPROD in addition to paid212Cell',S=215,C=215,F=215,B='215',W=22,risk='NR/L2/L3',category='DIAGNOSTIC_STRESS_PARAMETER',actual_execution='HISTORICAL_REFERENCE_NOT_IMPLEMENTABLE_PREPARATION')])
    table(A,'operating_regime_scenario_register.csv',envs);table(C,'operating_regime_parameter_register.csv',envs)
    docs={
    'research_data_strategy.md':'''# 研究定位

正式研究路线为Real-case-informed parametric computational study。保留真实汽车网络、完整BOM10/6/4、20/1/1路径、28组3003 BEV、非电池背景、原截止期及U0档案。正常运营、专用准备资源、相对经济费用和结构风险可以透明设计；不以完整企业商业数据缺失阻塞所有参数化研究。设计因子不能覆盖原实际值NULL，不把模拟参数当企业观测。研究主线仍为Buffer form × Buffer position × Disruption location。
''',
    'calibration_vs_experiment_readiness.md':'''# 校准与准入分离

真实经济、运营及风险校准、完整企业实证仍BLOCK。模型映射错误会阻塞数学有效性；参数单位/来源不清和正常物料双计会阻塞参数化实例；正式协议/独立留出未冻结会阻塞正式执行。缺真实企业预算本身只限制现实投资回报解释，不阻塞一致标准化经济模型。当前数学域有效且独立Pilot已认证后，可进入正式参数化协议冻结；并不自动授权正式计算。
''',
    'operating_regime_design.md':'''# 运营环境设计

D0是RSP-C保护覆盖子系统；DB只变预算，DR独立变专用资源。实际扩展同时改变S、C、F与B，明确命名DB_DR_COMMON_DEMAND_ENVELOPE，不能伪称只增预算造成效果。普通电池供应继续0。DIAG增加免费组件，另列不作经济政策。DO是未来独立普通运营环境，不能用2378反推参数。

候选E0保留原数据记录作基准：原始工作簿有正的初始/历史电池信用，D0仅按已声明RSP-C边界不纳入。E1—E4按lambda_M=M/D、lambda_P=P/D、lambda_F=F/D描述物料、生产、运输相对覆盖；D=3003>0。M用逐组件齐套并检查到达+加工+运输截止，P/F用按截止期切割的可完成/可到达量，不把全部cap相加当服务量，不把min(lambda)当真实服务率。

未来可透明指定M_ref=D，P_ref=D，F_ref=D及各自零/边界/充分设计域，但本轮不实施数值DO模型。时间分布必须单独按合法路径构造，不能靠放大0供应生成到货；保留明确研究输入标签和原始差异。当前DB/DR政策已足以检验可行库存暴露，且普通信用需要独立认证接口，本轮DO仅设计。
''',
    'normalized_economic_design.md':'''# 标准化经济账

完整10/6/4组件组合取得费1，n=c+t+o，实际准备加工p=t+o、运输f=o，现金/代理准备支出C=n+alpha*p+beta*f。当前alpha=1/4、beta=1/10为继承的设计因子，不是企业观测。终端c_C=1,c_T=1+alpha,c_O=1+alpha+beta只作同一流账的恒等参照，不能再重复加Pack材料总价值。每件物料只购置一次。

节点持有、WIP/在途占资、机会成本与实际支出分别记账。原实际值未知；当前0为控制因子，不称真实零费用。未来相对成本先冻结非负网格或切换面，而非以观察到的翻转选区间。预注册例如alpha,beta∈{0,1/4,1/2}可用于独立设计，不宣称行业范围，不在本轮求解；若改变货币/基准，费用和B须同尺度。目标维持最大最坏服务、固定最优服务后最小同一费用；不使用epsilon。

需求D只是指定准备资源的可复现参照，不是全域保护库存足够界。尤其L1部分放行可使支持D服务所需Cell大于D，不能把S=D误证为全球资源充分。三个3003套政策共享预算上限4054.05，但实际费用分别3003、3753.75、4054.05；同量不等支出，不能说已得到同预算最优对照。
''',
    'parametric_risk_design.md':'''# U_PARAM候选，不实施

U0原55轨迹不改；U1保留已认证结构端点与阈值，100%中断不是典型概率。U_PARAM可由位置{L1,L2,L3}、损失因子{0,1/4,1/2,3/4}及独立完全中断端点、开始相对期{1,7,14}、持续期{1,7,14}并按履约末端截断、骤然/单调渐进恢复构成候选因素规则。有效作用按20/1/1、可生产起点/到达截止重新标识；不把无影响组合静默删除。该规则是独立评价设计建议，不将旧阈值区间附近加密选点，不宣称源于真实企业概率。

L1需非递减累计放行函数，L2/L3作用各自指定弧逐期容量；不将L1改为采购/收货。组合风险只提结构语义和规模审查，本轮不建新组合模型、不引入Gamma。U2另需真实事件映射来源，现0当前案例定量映射限制仍保留。正式因素表、组合抽样及校验器需下一阶段结果盲冻，未实施U_PARAM/U2。
''',
    'experimental_instance_hierarchy.md':'''# 实例三层

Layer1保留3003 BEV、28组、原网络/BOM/期窗与D0/U0供历史复现。Layer2是本轮及历史DB/DR/DIAG探索，不伪装独立测试。Layer3为未执行的正式结果盲冻评价：在保持物料守恒/同单位的前提下独立选预算、资源、费用及风险因素；网络扩规模必须给合法生成器，不能把同一网络不同种子叫独立供应链。

优先确定性因素设计。重复单位是独立实例/环境与政策对照，不是55条风险当55个独立网络实验。若随机化，冻结生成器版本、分布、种子、范围、失败/未认证处理、统计单位；若不随机化，不报告无意义p值。不为样本量制造大量等价RHS。当前只定义体系，不生成正式评价样本。
''',
    'development_holdout_separation.md':'''# 开发与正式评价隔离

全部既有Pilot和本轮结果属于已观察开发/机制证据；不可作为独立留出。下一阶段先定命题及通过/否定标准，按物理界、透明因子规则生成未观察参数组合，冻结完整清单和SHA后再人工授权。不能用风险激活与否、联合增益正负筛选正式样本；失败/零效应保留。历史阈值及2378不能成为训练或独立评价的有利取值目标。设计确定性因子并不意味着必须随机划分，但需明确哪些观察曾用于设计。
''',
    'scientific_validity_requirements.md':'''# 科学有效性

参数化结果允许条件性结论：在声明预算、资源、费用、风险及运营域下的可形成库存、最坏服务、状态替代和交互。不能推断真实企业最佳库存、经济节约、投资回报、风险频率或实际缺货率。可行固定政策不等于鲁棒最优；局部紧绑定不等于风险因果损失；数值同值不等于输入等价；简单库存位置机制与一般投影不等于原创。

每项贡献给命题、假设、数学证据或独立精确数值、反例、条件范围、先行文献与最小缺口。模型及实例验证和科学支持分开，零结果不作为程序失败。
''',
    'formal_parametric_experiment_entry_gate.md':'''# 正式参数化评价准入

要求：有效模型与边界；参数来源/单位；原始和设计数据分离；运营/准备物理可行；费用不重复；L1/L2/L3语义正确；研究结论范围；开发/正式隔离；完整实例/指标/失败协议及SHA冻结；独立矩阵和物料时间成本认证；实时资源门槛；正式人工授权。

真实企业完整校准不是普遍必要条件。当前允许准备下一阶段协议；正式实例清单、独立留出/因素表、完整结果盲冻和人工执行授权尚未完成，因此FORMAL_PARAMETRIC_EXPERIMENT_READY不得报执行GO，FORMAL_SOLVER_EXECUTION_AUTHORIZED=false。无需为相同基线再组织大规模重复审计；最小下一步是冻结独立评价协议。
'''}
    for filename,value in docs.items():text(C,filename,value)


def audit_tables(evidence):
    results=evidence['results'];tasks={t['task_id']:t for t in load(A/'frozen_tasks.json')};sources=load(A/'frozen_policy_sources.json')
    certification=[];timing=[];policies=[];matched=[];periods=[]
    for tid,r in results.items():
        context=gz(Path(r['artifact_directory'])/'context.json.gz');original=gz(Path(r['artifact_directory'])/'original_spec.json.gz')
        runtime=0
        for record in r['records']:
            raw=gz(record['raw_file']);cert=load(record['certificate_file']);snap=raw['snapshot'];runtime+=snap['solver_runtime']
            assert snap['status']=='OPTIMAL' and cert['physical_certificate']['independent_material_time_cost_pass']
            certification.append(dict(task_id=tid,stage=record['stage'],status=snap['status'],objective=snap['objective_value'],bound=snap['objective_bound'],gap=snap['gap'],exact_value=cert['optimality_certificate']['unscaled_value'],lattice_spacing=cert['optimality_certificate']['lattice_spacing'],solver_Runtime=snap['solver_runtime'],NodeCount=snap['nodes'],certificate=record['certificate_file'],certificate_sha256=digest(record['certificate_file']),raw=record['raw_file'],raw_sha256=digest(record['raw_file'])))
        timing.append(dict(task_id=tid,environment=tasks[tid]['environment_id'],new_calls=r['native_optimize_invocations'],native_Runtime=runtime,variables=len(original['variables']),integer_variables=sum(bool(v['integer']) for v in original['variables'].values()),constraints=len(original['rows']),nonzero_coefficients=sum(len(row['expression']['terms']) for row in original['rows']),scenarios=len(context['profiles']),peak_sampled_root_RSS=r['peak_sampled_process_RSS_bytes'],task_wall=None,phase_times_source='runtime_phase_events.csv;separate labels,nested durations not additive'))
        del original
        if tasks[tid]['kind']!='FIXED_PREPARATION_EVALUATION':
            x=r['fixed_preparation_source']['preparation_values'];policies.append(dict(policy_id=tid,source_task_id=tid,environment_id=tasks[tid]['environment_id'],budget=context['preparation']['budget'],W=context['preparation']['window'],S=context['preparation']['supply'],C=context['preparation']['production'],F=context['preparation']['transport'],x_C=x['x_C'],components=[10*x['x_C'],6*x['x_C'],4*x['x_C']],x_T=x['x_T'],x_O=x['x_O'],pipeline_at_reveal=[x.get('pre|'+key+'|0') for key in ('U','WIP','V')],cost=str(expense(r)),worst_service=str(q(r)),source_status='EXACT_LEXICOGRAPHIC_OPTIMUM',terminal_ranges=r['R1_ranges'],policy_hash=r['fixed_preparation_source_sha256']))
            continue
        pol=tid.rsplit('__',1)[0];source=sources[pol];values=source['preparation_values'];n=values['x_C']+values['x_T']+values['x_O']
        if tid.endswith('__NR'):
            policies.append(dict(policy_id=pol,source_task_id=source['task_id'],environment_id=tasks[tid]['environment_id'],budget=context['preparation']['budget'],W=context['preparation']['window'],S=context['preparation']['supply'],C=context['preparation']['production'],F=context['preparation']['transport'],x_C=values['x_C'],components=[10*values['x_C'],6*values['x_C'],4*values['x_C']],x_T=values['x_T'],x_O=values['x_O'],pipeline_at_reveal=[values['pre|'+key+'|0'] for key in ('U','WIP','V')],cost=source['exact_cost'],normal_service=str(q(r)),source_status='CANONICAL_JIT_FEASIBLE_NOT_GLOBAL_OPTIMUM',policy_hash=identity(source)))
        else:
            nr=results[pol+'__NR'];loss=q(nr)-q(r);assert loss>=0
            matched.append(dict(policy_id=pol,environment_id=tasks[tid]['environment_id'],risk=tasks[tid]['scenario_ids'][0],risk_layer=tid.rsplit('__',1)[1],NR_task=pol+'__NR',risk_task=tid,Q_NR=str(q(nr)),Q_risk=str(q(r)),D=str(loss),relative_loss=str(loss/q(nr)) if q(nr)>0 else None,NR_lower=str(q(nr)),NR_upper=str(q(nr)),risk_lower=str(q(r)),risk_upper=str(q(r)),policy_hash=identity(source),network_identity=context['network_identity'],normal_supply='FROZEN_RSP_C_ZERO',budget=context['preparation']['budget'],actual_prepare_cost=source['exact_cost'],certification='INDEPENDENT_EXACT_MATCHED_PAIR',evidence_type='FEASIBLE_POLICY_MIGRATION_EVIDENCE' if loss else 'PHYSICAL_BOUND_EVIDENCE;NO_EFFECT_OBSERVED',NR_certificate=nr['records'][0]['certificate_file'],risk_certificate=r['records'][0]['certificate_file']))
        raw=gz(r['records'][0]['raw_file']);aliases=gz(Path(r['artifact_directory'])/'variable_aliases.json.gz')['columns'];v={k:round(raw['snapshot']['values'][a]) for k,a in aliases.items()};profile=context['profiles'][0];prefix='post|'+profile['name']+'|';last=0
        for j,t in enumerate(profile['periods']):
            release=v[prefix+'K|'+str(t)];pflow=v[prefix+f'q|battery-supplier_prod|battery-supplier_inv|BEV|{t}'];fflow=v[prefix+f'q|battery-supplier_inv|zp7|BEV|{t}']
            periods.append(dict(task_id=tid,policy_id=pol,period=t,normal_component_receipts=0,normal_battery_initial=0,historical_battery_arrivals=0,protective_C=values['x_C'],total_protective_kit=n,cumulative_release=release,release_increment=release-last,component_released=[b*(release-last) for b in (10,6,4)],component_consumed=[b*pflow for b in (10,6,4)],component_inventory=[v[prefix+f'I|battery-supplier_prod|componment_battery{k}|{t}'] for k in (1,2,3)],production_flow=pflow,normal_P=294,disrupted_P=str(294*F(profile['production'][j])),P_slack=str(294*F(profile['production'][j])-pflow),T1_inventory=v[prefix+f'I|battery-supplier_inv|BEV|{t}'],transport_flow=fflow,normal_F=294,disrupted_F=str(294*F(profile['transport'][j])),F_slack=str(294*F(profile['transport'][j])-fflow),OEM_inventory=v[prefix+f'I|zp7|BEV|{t}'],production_completion=t+1,transport_arrival=t+1,order_deadline_range='61..74',classification='WITNESS_TIGHTNESS_ONLY;causal value only in matched_risk_exposure_results.csv'))
            last=release
    table(A,'feasible_buffer_policy_results.csv',policies);table(A,'matched_risk_exposure_results.csv',matched)
    table(A,'bottleneck_migration_evidence.csv',periods);table(A,'runtime_and_resource_statistics.csv',timing);table(A,'exact_stage_certification.csv',certification)
    table(A,'optimization_budget_accounting.csv',[dict(task_id=t['task_id'],planned=t['maximum_optimizer_calls'],actual=results[t['task_id']]['native_optimize_invocations'] if t['task_id'] in results else 0,status='CERTIFIED' if t['task_id'] in results else 'NOT_EXECUTED') for t in tasks.values()])
    table(A,'failure_register.csv',[] if evidence['error'] is None else [evidence['error']],['type','message','traceback'])
    bounds=[]
    for env,S,Cp,Fp,budget in [('D0',215,215,215,F(215)),('D0_C108',215,108,215,F(215)),('DB_SAT',215,215,215,F(1161,4)),('DB_DR_COMMON_DEMAND_ENVELOPE',3003,3003,3003,F(81081,20))]:
        for state,cap,price in [('Cell',S,F(1)),('T1',min(S,Cp),F(5,4)),('OEM',min(S,Cp,Fp),F(27,20))]:bounds.append(dict(environment=env,state=state,W=22,without_budget_formation_bound=cap,with_budget_formation_bound=min(cap,int(budget/price)),budget=str(budget),unit='complete10/6/4kit or Pack',formula='min(S,min_i floor(S_i/b_i),C if Pack,F if OEM,floor(B/c_state));W meets20/21/22',tightness='TIGHT_FOR_PURE_FORMATION_BY_CANONICAL_JIT;NOT_SERVICE_OPTIMUM',effective_service_bound='min(path_eligible_demand,formed_quantity);L1/caps/nonbattery/deadlines may tighten',common_feasible_constraint='c+t+o<=S;t+o<=C;o<=F;do not add individual maxima',component_units='[10,6,4] per complete kit',scope='Given designed resource envelope;D3003 is not unconditional physical max'))
    table(A,'physical_buffer_upper_bounds.csv',bounds)
    table(A,'budget_coverage_design.csv',[dict(environment='D0',B='215',pure_Cell_max=215,pure_T1_max=172,pure_OEM_max=159,source='frozen input',economic_meaning='normalized resource allocation,not enterprise dollars'),dict(environment='DB_T_BOUNDARY',B='1075/4',pure_Cell_max=215,pure_T1_max=215,pure_OEM_max=199,source='215*5/4',economic_meaning='Dedicated material supply still limits total N215'),dict(environment='DB_FULL_BOUNDARY',B='1161/4',pure_Cell_max=215,pure_T1_max=215,pure_OEM_max=215,source='215*27/20',economic_meaning='Budget nonbinding for entire original Q formation simplex'),dict(environment='DB_DR_COMMON_DEMAND_ENVELOPE',B='81081/20',pure_Cell_max=3003,pure_T1_max=3003,pure_OEM_max=3003,source='D*27/20;S=C=F=D',economic_meaning='Design factor,not proof of global service sufficiency')])
    table(A,'preparation_resource_coverage.csv',[dict(environment='D0',S=215,C=215,F=215,W=22,meaning='Total research quotas;production/transport <=N<=215;capacity already enough for all215 material units,price matters'),dict(environment='D0_C108',S=215,C=108,F=215,W=22,meaning='Pack formation competes with Cell purchase under common budget'),dict(environment='DR_C_F_ONLY',S=215,C=3003,F=3003,W=22,meaning='Redundant by material/budget cut;not separately solved'),dict(environment='DB_DR_COMMON_DEMAND_ENVELOPE',S=3003,C=3003,F=3003,W=22,meaning='Explicit Q-only dedicated rates unspecified;can concentrate all work;not implied by post normal294 capacity or enterprise spare resources')])
    return policies,matched,certification,timing


def diagnostic_trace():
    old=load(ROOT/'docs/phase22_b0_risk_exposure_pilot/execution_evidence.json')['results'];data=[]
    for tid in ('Cell__R1','Cell__R1_L2','Cell__R1_L3'):
        r=old[tid];archive=Path(r['artifact_directory']);ctx=gz(archive/'context.json.gz');raw=gz(r['records'][0]['raw_file']);aliases=gz(archive/'variable_aliases.json.gz')['columns'];v={k:round(raw['snapshot']['values'][a]) for k,a in aliases.items()};pre='post|'+ctx['profiles'][0]['name']+'|'
        production=sum(v[pre+f'q|battery-supplier_prod|battery-supplier_inv|BEV|{t}'] for t in range(61,75));released=v[pre+'K|74'];initial=dict((tuple(k),value) for k,value in ctx['network']['initial'])
        for i,b in enumerate((10,6,4),1):
            item='componment_battery'+str(i)
            data.append(dict(task_id=tid,Q_exact=str(q(r)),node='battery-supplier_prod',item=item,old_normal_initial=0,diagnostic_normal_initial=initial['battery-supplier_prod',item],increase_allowed=2791*b,protected_C_unchanged=212,component_per_kit=b,actual_total_component_consumption=b*production,source_specific_actual_usage=None,diagnostic_usage_lower_bound=b*max(0,production-released),diagnostic_usage_upper_bound=b*min(2791,production),source_attribution_limitation='Fungible components;separate source consumption not identifiable from original primal',end_inventory=v[pre+f'I|battery-supplier_prod|{item}|74'],release_protective_only=released*b,diagnostic_arrival_period=60,constraint_id=pre+f'balance|battery-supplier_prod|{item}|61',initial_row_source='context.network.initial',scope='DIAG_FREE_EXOGENOUS_INITIAL_NOT_ECONOMIC_POLICY',policy_unchanged=True,all_components_relaxed=True,leads_unchanged='20/1/1',L1_not_applied_to_diagnostic_initial=True,input_context_sha256=r['context_sha256'],model_sha256=r['model_sha256'],raw_sha256=digest(r['records'][0]['raw_file'])))
    table(A,'diagnostic_relaxation_traceability.csv',data)


def main():
    evidence=load(A/'execution_evidence.json');assert evidence['error'] is None and len(evidence['results'])==21 and evidence['calls']==54
    assert not load(A/'scoped_solver_authorization.json')['execution_authorized']
    facts=load(A/'case_facts.json');theory();literature();strategy(facts);policies,matched,certification,timing=audit_tables(evidence);diagnostic_trace()
    prior_run=Path(load(ROOT/'docs/phase22_b0_mechanism_pilot_batch1/run_identity.json')['runroot']);full=result(prior_run,'OPT_020')
    old_spec=load(Path(full['artifact_directory'])/'model_identity.json')
    common=dict(load(A/'frozen_tasks.json')[0]['config'],support='Full');assert old_spec['task']['config']==common
    values={s:q(evidence['results']['C108_'+s]) for s in ('CELL','T1','OEM')};joint=q(full)-max(values.values());assert joint>=40
    text(A,'conditional_joint_value_certificate.md',f'''# 共同C108条件的精确联合价值

历史Full OPT_020：V_F={q(full)}，费用{expense(full)}，完整checkpoint和原始工件SHA核验通过；其原task.config与本轮共同资源环境逐字段一致，仅纯状态支持约束分别改变。Full来源{full['artifact_directory']}，模型SHA={full['model_sha256']}，上下文SHA={full['context_sha256']}。

本轮三纯状态均原ALL55、同B215/W22/S215/C108/F215、原追索和完整物料/时间账。V_C={values['CELL']}，V_T={values['T1']}，V_O={values['OEM']}。每项12阶段均认证最大服务、固定服务后最小费用、终端坐标与总量范围。精确Delta_joint={q(full)}-max({values['CELL']},{values['T1']},{values['OEM']})={joint}。历史至少40是先验有效界；只有本轮精确认证后才可报此精确差值。中心Full172与T1172仍Delta0，不删除。

认证详情exact_stage_certification.csv，完整来源通过历史保护登记而非目标值相等复用。旧Full时间轨迹未重新选择；本轮三纯状态保留其认证费用及全部终端范围，不以单一代表解宣称轨迹唯一。
''')
    text(A,'conditional_joint_value_review.md',f'''# 联合价值解释

当前C108精确Delta={joint}；中心Delta=0。低准备加工配额使Pack单状态上限受限，剩余预算可购置Cell形成额外保障；这是同预算、同运营和风险域下的条件性互补。不能说Full普遍严格更优，也不能以“效率高”推导完整模型常数边际生产率。参见T3—T5与K变化反例。
''')
    structural_certificates(evidence)
    write_conclusions(evidence,policies,matched,values,joint,timing)
    verify_and_manifest(evidence)


def write_conclusions(evidence,policies,matched,values,joint,timing):
    exposed={layer:any(F(r['D'])>0 and r['policy_id'].startswith('DBDR_') for r in matched if r['risk_layer']==layer) for layer in ('L2','L3')}
    db_no_loss=all(F(r['D'])==0 for r in matched if r['policy_id'].startswith('DB_'))
    table(A,'historical_reuse_audit.csv',[dict(task_id='OPT_020',role='EXACT_FULL_REFERENCE_FOR_C108_JOINT_VALUE',reuse_status='CERTIFIED_SAME_FULL_ENVIRONMENT_AND_OBJECTIVE',new_optimize_calls=0,source='../phase22_b0_mechanism_pilot_batch1/run_identity.json'),dict(task_id='PREVIOUS_ABLATION_AND_RISK_EXPOSURE',role='BASELINE_AND_DIAGNOSTIC_REFERENCES',reuse_status='REFERENCED_NOT_RECLASSIFIED_AS_NEW_TASKS',new_optimize_calls=0,source='../phase22_b0_integrated_mechanism_review/sha256_manifest.csv')])
    text(A,'service_scope_and_denominator_review.md','''# 服务范围与正常供给

nominal_total_demand=3003 BEV、28组；raw VIN=28000。risk_exposed_demand=3003为模型潜在暴露订单，不是实测中断归因。eligible_service_demand=3003表示全部28组进入按期服务目标；Cell/T1/OEM最早可到OEM63/62/61，对应必要截止期可达订单上界2658/2951/3003，非精确可交付量。订单释放时刻和实际风险前已完成数量UNKNOWN；due不能当release/完成日期。tau60，post61..74，period_days=NULL。

normal_certified_service以各固定政策匹配NR精确值列于feasible_buffer_policy_results.csv及matched_risk_exposure_results.csv；原企业正常服务UNKNOWN。No-buffer的NR0不是从worst0猜测：旧analytic_zero_buffer_certificates.json有NR矩阵/物理见证以及零电池物料割上界0。Cell104、T1172、OEM159、Mixed148的worst与DIAG-NR2378各属不同政策、预算/资源/环境，原表引用保留，不能跨环境直接相减。

原工作簿PROD组件初始为(930,558,372)=93套，OEM52Pack；历史OEM到货200@61、T1到货159@61，组件947套@66、422套@73、424套@80。全部原始记录存在而非数据遗失。原RSP-C人为研究边界排除这些电池信用，保留非电池背景；其目的是专用保护覆盖，不是给真实企业常规业务定量预测。因此主分类REGIME_B，兼有REGIME_C局部运营窗。

原外部电池输入资格在上游，正弧容量2058组件流量在67/74；20期运输到87/94，均在履约窗外。即忽略日历从61发运也在81到达。不能把资格或容量当已承诺供货。原max_flow字段为上限，未提供电池承诺正常生产量；正常采购数量未知。

仅为说明原始时间范围，按最晚截止74，组件须至PROD不晚于72：可计93+947=1040套；T1先到Pack159、OEM52+200=252；电池材料必要服务上界1040+159+252=1451，尚未考虑各早期截止、共享资源或非电池瓶颈。不是原始运营网络的认证NR最优值；422@73和424@80均不能按20/1/1路径在74前完成服务。

若报告Q/3003，只能称当前模型3003订单的覆盖比例，不能称现实企业服务率；本轮主要报告Q与匹配损失，不混用172/3003、215/3003或2378/3003作实证率。原915为保护文件清单条目，U0独立轨迹55，不能作为915条事件样本。
''')
    text(A,'operating_regime_revision_proposal.md',f'''# 运营环境建议

现有D0是明示的保护覆盖研究域，未发现确切BOM/供给映射错误；不修改正式代码。DB边界政策无独立L2/L3损失：{db_no_loss}。共同需求参照的合法DB/DR政策在原U0下L2/L3暴露分别{exposed}。这不等于原U0定量校准错误；也无需用免费供给R1来充当保护政策。

本轮DO只设计，不实际运行。普通库存恢复需要独立状态/见证认证，原builder明确拒绝普通电池信用；不借DIAG白名单伪装DO。可行DB/DR已提供直接研究问题的对照，当前没有强制DO的必要性。未来若比较正常供给覆盖，可单独冻结E0原数据恢复与E1—E4合法时间供给设计；不以2378为目标，不把原始记录当观察到的企业完整运营计划。
''')
    text(A,'operating_regime_pilot_report.md',f'''# 运营环境、预算覆盖与可行政策Pilot

本轮54/60次新增优化，21新任务认证；C108三纯状态各12阶段，六个规范JIT政策各NR/L2/L3共18次。精确认证沿用原矩阵与独立物料/时间/费用实现；零失败和资源异常。历史OPT020为共同C108 Full精确参考，未重解。其他历史结果仅作已核验基线/DIAG证据。

D0原S215限制N<=215，B215对应纯状态形成最大C215、T172、O159。预算提高至268.75可形成215T，290.25可覆盖整个原Q物理形成立体；单纯提高C/F也不能越过S215/B215。共同DB/DR设置S=C=F=3003及B4054.05，来源是需求参照和最大纯状态取得费用，非观察到的2378或激活边界；它是专用Q总配额假设，不是正常294逐期产能、不是企业真实剩余能力。不含逐期率是重要适用限制。

三纯状态V_C/V_T/V_O={values}，Full旧值148，精确联合差{joint}。中心联合差0保留。固定政策数量、成本、NR与受扰Q及损失见两张结果CSV；同量不等费用，共同预算上限内的指定政策不代表最优政策比较。L2/L3原U0代表保留不变；未重做旧全中断/阈值，不运行U_PARAM、U2或Batch3。

正常供给、分母及R1来源见本目录各审计表；组件来源混同后不能唯一识别消耗了多少“免费”组件，因此只报告精确总消耗和可证明归因上下界，不虚构源特定实际用量。DIAG与合法准备在NR/L2/L3完全放行时可能产生相同有效物料平衡，但预算、PRE轨迹、L1作用和身份不同，不直接复用为同一个标签。

模型scope仍为案例结构支持的参数化计算研究；真实校准和完整实证保持BLOCK。数学有效性、探索性程序完成与正式评价准入分离；本轮关闭限定授权，下一阶段可冻结正式参数化协议但不得自动执行。
''')
    theorem_rows=[('T1','P0=P1 terminal projection','PROVED_UNDER_STATED_ASSUMPTIONS','P0_P1_projection_proof.md','Current Q/no-calendar/zero cross-reveal pipeline;not general flow theorem'),('T2','Free-JIT minimal time cost and fixed pipeline exposure','PROVED_UNDER_STATED_ASSUMPTIONS','aggregation_counterexamples.md','Must modify aggregate coefficients for charges;no original P0 code change'),('T3','Full weak dominance','PROVED','conditional_joint_value_theory.md','Basic feasible-set inclusion;not originality claim'),('T4','Mixed feasible lower bound minus single-state upper bound','VALID_BOUND','conditional_joint_value_theory.md','Current C108 exact certificate in operating folder'),('T5','Strict mixed value in simplified efficiency model','PROVED_UNDER_STATED_ASSUMPTIONS','conditional_joint_value_theory.md','Continuous two-state toy model only'),('T6','Matched risk loss nonnegative and common-optimum criterion','PROVED','risk_masking_conditions.md','Only restored feasible-domain inclusion,attained optima'),('T7','Supply-limited nonactivation in static serial min model','PROVED_UNDER_STATED_ASSUMPTIONS','risk_masking_conditions.md','Not exact multi-period service formula'),('T8','D0 service <=prepared complete material;normal battery cap redundancy','VALID_BOUND','risk_masking_conditions.md','D0 N<=215,normal perperiod294;no global disruption nonactivation inference'),('T9','Pointwise same-layer domain dominance','PROVED_UNDER_STATED_ASSUMPTIONS','risk_dominance_analysis.md','No cross-family full-domain ordering established')]
    theorem_rows.append(('T10','Uniform L2-vs-L3 family ordering fails in shared expanded domain','COUNTEREXAMPLE','risk_order_reversal_certificate.md','Cell:L2 worse;T1:L3 worse;no complete Cell L1 or global-worst-switch claim'))
    table(B,'theorem_candidate_register.csv',[dict(theorem_id=k,expression=expr,evidence_status=status,assumptions_proof_counterexample=file,scope=scope,code='prefab_b0_parametric.direct/preparation;prefab_b0_mechanism.execution.certification',literature_relation='Basic projection/inclusion or case-specific instantiation;novelty not proved') for k,expr,status,file,scope in theorem_rows])
    gaps=[dict(gap='Global cross-family risk dominance',status='NOT_IDENTIFIED',required='All-policy feasible-domain/optimal-value proof;finite tested policy ordering insufficient'),dict(gap='L2/L3 change optimized first-stage policy set',status='NOT_EXECUTED',required='Separate risk-subset optimization and cross-risk policy evaluation under future protocol'),dict(gap='DO ordinary supply recourse certification',status='NOT_EXECUTED',required='Independent normal-supply model/context and certifier acceptance;not needed to establish current legal DB/DR exposure'),dict(gap='Formal independent evaluation',status='NOT_EXECUTED',required='Result-blind complete instance/factor/protocol freeze and explicit authorization'),dict(gap='Novel theoretical contribution beyond prior art',status='INSUFFICIENT_EVIDENCE',required='Compare precise assumptions/results to full texts;simple projection/complementarity is not sufficient'),dict(gap='Actual case economics/operations/risk frequency',status='INSUFFICIENT_EVIDENCE',required='Only necessary for empirical claims,not universal gate for parametric experiments')]
    table(D,'remaining_identification_gaps.csv',gaps)
    gaps[0]=dict(gap='Global L1-family dominance and full-U0 worst-set switch',status='NOT_IDENTIFIED',required='Expanded Cell L1 minimum not certified;uniform L2/L3 family order already refuted by two exact policies;do not confuse these conclusions')
    table(D,'remaining_identification_gaps.csv',gaps)
    claims=[dict(claim='Formation-constrained conditional joint value',evidence=f'center0;C108 exact{joint}',status='SUPPORTED_IN_TESTED_DOMAIN',scope='Same D0/U0 resources;not universal strict superiority',required='Independent evaluation over pre-frozen resources/cost factors',review_risk='Do not claim general complementarity first'),dict(claim='Feasible buffer policy changes original-risk exposure',evidence=str(exposed)+';matched_risk_exposure_results.csv',status='SUPPORTED_IN_TESTED_DOMAIN' if any(exposed.values()) else 'NO_EFFECT_OBSERVED',scope='Designated DB/DR dedicated Q-resource envelope;fixed policies only',required='First-stage optimum-set/risk-subset comparison',review_risk='Not real-case event calibration or LEVEL4'),dict(claim='P0 exact aggregation in current Q domain',evidence='T1 constructive proof plus282 tests andold9 pairs',status='PROVED_UNDER_STATED_ASSUMPTIONS',scope='No calendars/rates,cross-reveal pipeline or unadjusted time costs',required='Independent implementation acceptance and formal protocol',review_risk='Likely methodological property,not original general theorem'),dict(claim='P1/P2/CCG necessity',evidence='No independent P1 value in Q;T2 can aggregate some time costs;native runtime measured separately',status='NOT_SUPPORTED_IN_TESTED_DOMAIN',scope='Current tractable direct cases only',required='Need actual added assumptions or computational bottleneck',review_risk='Engineering/checking time is not native mathematical difficulty')]
    claims.append(dict(claim='Configuration-dependent original U0 risk-family ordering',evidence='Cell854<928;T12672>1001;38 pointwise family-vector comparisons',status='COUNTEREXAMPLE_TO_UNIFORM_L2_L3_ORDER',scope='Common expanded Q-resource domain and budget;not global worst-family switch',required='L1-family and optimized-policy-set comparison if claiming full worst-risk/LEVEL4 effects',review_risk='Case-specific evidence,not new general dominance theorem'))
    table(D,'innovation_evidence_update.csv',claims)
    text(D,'research_contribution_decision.md',f'''# 贡献边界

保留候选：形成资源受限下的条件性联合值（C108精确{joint}，中心0）；同一原U0下合法专用库存政策与风险暴露的交互；当前自由时间域的可重构精确聚合及反例。前两项是基于真实结构的参数化机制，第三是数学性质；都不是实际企业观测。

一般多级库存、下游前置价值、库存/备用能力互补及标准网络流投影已有先行研究，不宣称原创。需要后续风险子集优化和固定政策评价才可证明风险对最优准备决策的价值；当前匹配固定政策损失只到LEVEL3，不自动LEVEL4。正式独立因子评价未运行，不能将探索性正结果当最终论文稳定结论。没有证据强迫开发正式C&CG或ML。
''')
    text(D,'model_selection_implications.md','''# 模型与算法候选

静态A保留忽略形成限制的基准。P0在T1所列Q域继续为主模型候选；P1是可达性/轨迹重构与聚合失效时备选。P2可用有经济意义的设计费用研究，但自由JIT下节点最小暴露0、固定管道暴露可改系数聚合，故非零费用不自动证明完整时间模型必要。逐期能力/日历/跨揭示状态扩展需另行验证。

本轮Direct原生Runtime单独统计；若工程墙钟更长，先改善解析/序列化/认证而不是据此宣称算法复杂度。本轮不开发C&CG，不新增AI。
''')
    text(D,'batch3_readiness_recommendation.md','''# 最小下一步

建议B：原Batch3保持D0历史基准，独立DB/DR扩展另列清单；不自动执行原220格。当前原M3固定政策矩阵主要来自D0，不能覆盖本轮新资源环境或替代LEVEL4风险子集最优集比较。原冻结优化清单含L1/L2/L3/Full集合选择，跨风险评价需与新政策全PRE身份逐格对齐。

优先进入一次明确的正式参数化协议冻结：保留原始结构；冻结独立预算/材料/生产运输覆盖与费用因子；将本轮和旧Pilot全部作为开发证据；选择未观察的确定性评价组合；规定纯状态/Full服务—费用—最优范围、匹配NR与风险结果；设精确认证和失败/资源规则。无需再开无目标大规模数据审计。DO不是强制下一步；只有需要正常供给覆盖比较时再独立设计认证。U_PARAM/U2仍只候选，勿事后重配风险以制造正效应。
''')
    text(D,'integrated_research_route_report.md',f'''# 综合研究路线审阅

ROUTE_A支持有限准备资源下联合库存的条件性增益，中心0与C108精确{joint}同时保留。ROUTE_B由合法DB/DR固定政策的匹配服务证据判定L2/L3={exposed}，不能升级为最优政策集改变。ROUTE_C普通供给DO本轮未执行，仅设计。ROUTE_D收缩普适风险位置优势和全部风险必激活的论断。ROUTE_E有T1/T2精确聚合与反例，但一般流投影/互补关系不作为原创优先权。

扩展共同域还出现严格风险族排序反例：Cell的L2/L3为854<928，T1为2672>1001。逐期向量比较证明所选轨迹分别达到各族最小值，因此否定该共同域上L2/L3的两方向统一支配。未认证扩展Cell的L1最小值，这不证明完整U0全局最坏族切换，也未证明最优第一阶段集合改变。详见risk_order_reversal_certificate.md及保留的静态见证迁移局限。

当前主路线为A+B+条件E；以真实结构支持的参数化计算评价推进，不以企业完整校准缺失否决数学研究。原始库存/在途存在，RSP-C明示排除，当前No-buffer NR0由精确物料割证书解释，不是企业零履约。预算215对T/O只覆盖原215套物理量的一部分；将预算升至290.25仍无法突破专用物料S215。扩大专用准备资源需与正常供给分账，不能把2791免费诊断组件当经济政策。

54次新增调用在独立60次授权内；21任务认证，旧OPT020严格复用作联合比较Full参考，未重跑历史任务。DO/U_PARAM/U2、Batch3、正式评价、C&CG和ML未执行。全部现有保护文件及新checkpoint/日志/MPS/见证/代码身份最终核验，科学证据与程序检查分开，限定授权关闭。下一步是结果盲冻的正式参数化协议，不是直接正式运行。
''')
    decisions(evidence,exposed,db_no_loss,joint)


def decisions(evidence,exposed,db_no_loss,joint):
    state={}
    def set_(key,value,source,scope='CURRENT_FROZEN_CASE_AND_DECLARED_Q_PARAMETRIC_DOMAIN',limitations='Not an empirical company estimate;formal independent evaluation remains unexecuted',counterexample='Center joint value0;different resources may give different result',next_task='Freeze independent formal parametric protocol before any new solver grant'):
        state[key]=dict(judgment=value,evidence_source=source,scope=scope,counterexample=counterexample,unresolved_limitations=limitations,next_recommendation=next_task)
    set_('BASELINE_INTEGRITY','PASS','historical_delivery_verification.txt;protected_input_sha256.csv;final delivery_verification.json',limitations='SHA verifies unchanged scientific artifacts,not empirical truth')
    set_('NORMAL_SUPPLY_SOURCE_IDENTIFIED','IDENTIFIED_DECLARED_RSP_C_BOUNDARY;COMMITTED_NORMAL_VOLUME_UNKNOWN','normal_supply_source_audit.csv;phase22.load_phase22;Phase20 RSP audit')
    set_('NO_BUFFER_ZERO_SERVICE_EXPLAINED','EXACT_NR_AND_WORST_ZERO_MATERIAL_CUT','prior analytic_zero_buffer_certificates.json',counterexample='Raw workbook has positive battery stock/pipeline deliberately excluded')
    set_('NORMAL_OPERATING_REGIME_CLASSIFIED','REGIME_B_WITH_REGIME_C_SUBSYSTEM_SCOPE','normal_operating_regime_classification.json',limitations='Not normal operating enterprise with additive safety stock')
    set_('SERVICE_SCOPE_VALIDITY','SUPPORTED_FOR_3003_ORDER_MODEL_COVERAGE','service_scope_and_denominator_review.md',limitations='Observed order release/precompleted counts/enterprise normal service unknown')
    set_('DIAGNOSTIC_RELAXATION_TRACEABILITY','SUPPORTED_WITH_SOURCE_USAGE_INTERVALS','diagnostic_relaxation_traceability.csv',limitations='Fungible source consumption cannot be uniquely assigned;only usage bounds')
    set_('NORMAL_PROTECTIVE_MATERIAL_SEPARATION','SUPPORTED','normal_vs_protective_material_ledger.csv;exact certificates',counterexample='DIAG free initial components bypass protection budget andL1')
    set_('ORIGINAL_MODEL_MAPPING_ISSUE','NO_CONFIRMED_MAPPING_ERROR;DECLARED_MODEL_ADAPTATION','phase22.py+case_adapter.py+normal supply audit',limitations='Not claiming model empirically complete;RSP-C exclusions materially limit interpretation')
    set_('PHYSICAL_BUFFER_UPPER_BOUND_VALIDITY','VALID_BOUND_GIVEN_SPECIFIED_QUOTAS','physical_buffer_upper_bounds.csv;T1 projection',limitations='D-based envelope is a designed quota,not global sufficient-buffer bound under partialL1')
    set_('ORIGINAL_BUDGET_COVERAGE','C215_T172_O159_WITHIN_S215','budget_coverage_design.csv',limitations='Formation upper bounds,not exact risk service')
    set_('EXPANDED_BUDGET_COVERAGE','DB_T215_AND_O215_CERTIFIED;S215_REMAINS_BINDING','feasible_buffer_policy_results.csv;budget_coverage_design.csv')
    set_('PREPARATION_RESOURCE_COVERAGE','S_C_F_DEMAND_ENVELOPE_DESIGNED_AND_CERTIFIED','preparation_resource_coverage.csv',limitations='Q quotas may concentrate;not QR or enterprise spare capability')
    set_('FEASIBLE_BUFFER_POLICY_CERTIFICATION','PASS_6_CANONICAL_POLICIES_18_EXACT_RECOURSE_TASKS','feasible_buffer_policy_results.csv;exact_stage_certification.csv',limitations='Designed fixed policies are not automatically optimized policies')
    for layer in ('L2','L3'):
        set_(layer+'_ACTIVATION_UNDER_FEASIBLE_POLICY','SUPPORTED_IN_TESTED_DOMAIN' if exposed[layer] else 'NO_EFFECT_OBSERVED','matched_risk_exposure_results.csv',scope='DB/DR dedicated resource changes;original U0 representatives;fixed fullPRE')
        set_(layer+'_ACTIVATION_UNDER_DIAGNOSTIC_RELAXATION','HISTORICAL_DIAGNOSTIC_EVIDENCE_ONLY','diagnostic_relaxation_traceability.csv',limitations='2791 uncharged initial kits are not economic preparation')
        set_(layer+'_PARAMETRIC_OPERATING_REGIME_EXPOSURE','NOT_EXECUTED','operating_regime_revision_proposal.md',scope='DO ordinary operating supply;distinct from prepared-resource DB/DR',next_task='Only design/independently certify DO if an additional operating-regime comparison is needed')
    set_('UPSTREAM_MASKING_EVIDENCE','SUPPORTED_BY_MATCHED_DIAGNOSTIC_AND_FEASIBLE_POLICY_EVIDENCE','matched_risk_exposure_results.csv;risk_masking_conditions.md',limitations='Material relief is not guaranteed to expose risk for every policy/environment')
    set_('BOTTLENECK_MIGRATION_EVIDENCE','SUPPORTED_IN_TESTED_DOMAIN_NOT_UNIQUE_BOTTLENECK','bottleneck_migration_evidence.csv;matched pairs',limitations='Witness tightness is not a unique binding-resource theorem')
    for layer in ('L2','L3'):set_(layer+'_RISK_DECISION_VALUE','LEVEL3_FIXED_POLICY_VALUE;LEVEL4_NOT_IDENTIFIED','matched_risk_exposure_results.csv',limitations='No risk-subset first-stage optimum-set comparison this round')
    set_('CONDITIONAL_JOINT_CONFIGURATION_VALUE',f'EXACT_{joint}_AT_C108;ZERO_AT_CENTER','conditional_joint_value_certificate.md')
    set_('JOINT_VALUE_LOWER_BOUND_VALIDITY','VALID_BOUND_40','conditional_joint_value_theory.md;historical exactOPT020')
    set_('JOINT_VALUE_EXACT_CERTIFICATION',f'EXACT_CERTIFIED_{joint}','exact_stage_certification.csv;conditional_joint_value_certificate.md')
    set_('NORMAL_OPERATING_REGIME_EXTENSION_REQUIRED','NOT_REQUIRED_FOR_CURRENT_FEASIBLE_POLICY_MECHANISM;OPTIONAL_FOR_NEW_SCOPE','operating_regime_revision_proposal.md')
    set_('OPERATING_REGIME_DESIGN_VALIDITY','CONDITIONAL_DESIGN;DO_NOT_EXECUTED','operating_regime_design.md;operating_regime_scenario_register.csv')
    set_('NORMALIZED_COST_DESIGN_VALIDITY','SUPPORTED_FLOW_BASED_NO_DUPLICATE_MATERIAL_VALUE','normalized_economic_design.md;independent cost certificate')
    set_('PARAMETRIC_RISK_DESIGN_VALIDITY','CANDIDATE_TRANSPARENT_FACTORS;NOT_IMPLEMENTED','parametric_risk_design.md')
    set_('U0_RISK_REVISION_REQUIRED','NOT_ESTABLISHED_PRESERVE_ALL55','U0 fixed catalogue;matched pairs;external evidence registers')
    set_('U_PARAM_CANDIDATE_DESIGN_READINESS','CONDITIONAL_READY_FOR_RESULT_BLIND_FREEZE','parametric_risk_design.md',limitations='Full factor table/combination selection and heldout instances not frozen')
    for key in ('P0_P1_PROJECTION_NECESSITY','P0_P1_PROJECTION_SUFFICIENCY','P0_P1_COST_EQUIVALENCE','P0_P1_RECOURSE_EQUIVALENCE'):set_(key,'PROVED_UNDER_STATED_ASSUMPTIONS','P0_P1_projection_proof.md;aggregation_counterexamples.md',limitations='Q,free timing,all prejobs complete,shared background,zero extra time cost or properly reaggregated charges')
    set_('P0_PRIMARY_MODEL_CANDIDATE','SUPPORTED_IN_CURRENT_Q_DOMAIN','T1/T2 and prior9 pairs',limitations='Not general QR/calendar/cross-reveal equivalence')
    set_('P1_INDEPENDENT_MODEL_VALUE','REACHABILITY_AND_RECONSTRUCTION_BASELINE;NO_Q_OBJECTIVE_GAIN','P0_P1_projection_proof.md;aggregation_counterexamples.md')
    set_('P2_ECONOMIC_EXTENSION_NECESSITY','NOT_AUTOMATIC;SOME_FREE_JIT_CHARGES_REAGGREGATE','T2 in aggregation_counterexamples.md',limitations='Meaningful designed time prices allowed;full temporal model only when needed')
    set_('JOINT_CONFIGURATION_THEOREM_STATUS','CONDITIONAL_SUFFICIENT_CERTIFICATE_AND_SIMPLIFIED_STRICT_GAIN_PROVED','conditional_joint_value_theory.md',limitations='General min-risk marginal efficiency theorem not claimed')
    set_('RISK_MASKING_THEOREM_STATUS','PROVED_CONDITIONAL_OPTIMUM_SET_AND_STATIC_CHAIN_PROPERTIES','risk_masking_conditions.md')
    set_('RISK_DOMINANCE_THEOREM_STATUS','PROVED_SAME_LAYER_POINTWISE;UNIFORM_L2_VS_L3_ORDER_REFUTED_IN_EXPANDED_DOMAIN','risk_dominance_analysis.md;risk_order_reversal_certificate.md',limitations='L1 full worst identity for expanded Cell remains uncertified;reversal is not a complete global worst-set switch')
    set_('STRUCTURAL_LITERATURE_NOVELTY','INSUFFICIENT_EVIDENCE_FOR_ORIGINAL_GENERAL_THEOREM','structural_literature_comparison.csv;literature_access_and_search.md',limitations='RMI/reserve capacity complementarity is prior art;Lucker full text still denied')
    set_('BUFFER_FORM_INNOVATION_EVIDENCE','PARTIALLY_SUPPORTED_CASE_SPECIFIC_FORMATION_AND_EXPOSURE','C108 certificate;matched pairs',limitations='Generic conversion/inventory protection is not novel')
    set_('BUFFER_POSITION_INNOVATION_EVIDENCE','SUPPORTED_CONDITIONALLY_NOT_UNIVERSAL_OEM_SUPERIORITY','DB/DR T1 vsOEM pairs',limitations='Equal material different expenditure;fixed-policy rather than fully optimized same-budget value')
    set_('RISK_MATCHING_INNOVATION_EVIDENCE','LEVEL3_SUPPORTED;OPTIMIZED_DECISION_VALUE_PENDING','matched pairs;remaining_identification_gaps.csv')
    set_('STRUCTURAL_AGGREGATION_CONTRIBUTION','PROVED_MODEL_SPECIFIC_PROPERTY;ORIGINALITY_NOT_ESTABLISHED','P0_P1_projection_proof.md;T2;literature comparison')
    set_('CCG_DEVELOPMENT_NECESSITY','NOT_JUSTIFIED_BY_CURRENT_NATIVE_RUNTIME','runtime_and_resource_statistics.csv;runtime_phase_events.csv',limitations='Separate native solver cost from Python certification/serialization;future larger cases unknown')
    set_('BATCH3_READINESS','CONDITIONAL_SEPARATE_PROTOCOL_AND_AUTHORIZATION','batch3_readiness_recommendation.md')
    set_('BATCH3_EXTENSION_REQUIRED','RECOMMEND_B_D0_BASELINE_PLUS_INDEPENDENT_DB_DR_EXTENSION','batch3_readiness_recommendation.md',limitations='Old220 cells not executed;new environments must not be represented as old preregistration')
    set_('PARAMETRIC_MODEL_VALIDITY','SUPPORTED_UNDER_EXPLICIT_Q_MODEL_ASSUMPTIONS','T1 and independent exact witness certification',limitations='Does not establish physical enterprise period-by-period capacity sufficiency')
    set_('PARAMETRIC_PARAMETER_DESIGN','SUPPORTED_SOURCE_CLASSES_AND_DESIGNED_FACTORS_SEPARATED','parameter_provenance_register.csv;frozen_design.json')
    set_('PARAMETRIC_INSTANCE_VALIDITY','PASS_CURRENT_21_TASKS_IN_DECLARED_SCOPE','exact_stage_certification.csv;case_facts.json')
    set_('PARAMETRIC_EXPERIMENT_READINESS','CONDITIONAL_READY_FOR_NEXT_PROTOCOL_FREEZE','formal_parametric_experiment_entry_gate.md',limitations='Real cost calibration is not a universal gate;holdout/protocol and execution authorization still required')
    set_('FORMAL_PARAMETRIC_PROTOCOL_READINESS','READY_FOR_FREEZE_WITH_RECORDED_SCOPE_LIMITS','formal_parametric_experiment_entry_gate.md')
    set_('FORMAL_PARAMETRIC_EXPERIMENT_READY','NOT_READY_PENDING_FROZEN_INDEPENDENT_INSTANCES_AND_AUTHORIZATION','development_holdout_separation.md;formal entry gate')
    for key in ('REAL_CASE_ECONOMIC_CALIBRATION','REAL_CASE_OPERATIONAL_CALIBRATION','REAL_CASE_RISK_CALIBRATION','EMPIRICAL_CASE_STUDY_READINESS'):set_(key,'BLOCK','prior economic/operating/event evidence;parameter provenance NULL fields',limitations='Limits empirical claims;does not automatically block parametric research')
    set_('FORMAL_SOLVER_EXECUTION_AUTHORIZED','FALSE','scoped_solver_authorization.json;formal entry gate',limitations='Exploratory54 calls completed;no new formal authorization')
    request=REQUEST.read_text(encoding='utf-8-sig');required=re.findall(r'^([A-Z][A-Z0-9_]+):',request.split('三十九、')[1].split('四十、')[0],re.M);assert set(required)<=set(state),set(required)-set(state)
    atomic_json(D/'research_route_decision.json',state)
    atomic_json(A/'operating_regime_pilot_decision.json',dict(statuses=state,program=dict(planned_new_tasks=21,certified_new_tasks=21,actual_new_calls=evidence['calls'],hard_cap=60,unused_allowance=60-evidence['calls'],failures=0,resource_exceptions=0,historical_exact_Full_reference_reused=1,historical_task_slots_reexecuted=0,DO_calls=0,ML_GNN_fits=0,formal_experiments=0,authorized=False)))
    structural_keys=[k for k in state if any(s in k for s in ('PROJECTION','THEOREM','AGGREGATION','COST_EQUIVALENCE','RECOURSE_EQUIVALENCE','LITERATURE_NOVELTY'))]
    atomic_json(B/'structural_contribution_decision.json',{k:state[k] for k in structural_keys})
    atomic_json(C/'parametric_research_strategy_decision.json',{k:v for k,v in state.items() if any(s in k for s in ('PARAMETRIC','CALIBRATION','EMPIRICAL','COST_DESIGN','OPERATING_REGIME_DESIGN','FORMAL_SOLVER'))})


def structural_certificates(evidence):
    results=evidence['results'];profiles=gz(Path(results['C108_CELL']['artifact_directory'])/'context.json.gz')['profiles'];catalog={p['name']:p for p in profiles};checks=[]
    for family,key in [('L2','production'),('L3','transport')]:
        selected=catalog[family+'_S3_LONG_GRADUAL']
        for profile in profiles:
            if profile['name']=='NR' or profile['name'].startswith(family+'_'):
                same_others=all(tuple(map(F,profile[k]))==tuple(map(F,selected[k])) for k in ('release','production','transport') if k!=key)
                ordered=all(F(a)<=F(b) for a,b in zip(selected[key],profile[key]))
                assert same_others and ordered
                checks.append(dict(family=family,selected=selected['name'],other=profile['name'],other_layers_equal=same_others,elementwise_selected_no_larger=ordered))
    assert len(checks)==38
    table(B,'risk_family_vector_dominance.csv',checks)
    sources=load(A/'frozen_policy_sources.json');c=sources['DBDR_CELL'];t=sources['DBDR_T1'];assert {k:v for k,v in c['config'].items() if k!='support'}=={k:v for k,v in t['config'].items() if k!='support'}
    c2,c3,t2,t3=(q(results[k]) for k in ('DBDR_CELL__L2','DBDR_CELL__L3','DBDR_T1__L2','DBDR_T1__L3'));assert c2<c3 and t2>t3
    evidence_rows=[dict(policy=k,Q_L2=str(q(results[k+'__L2'])),Q_L3=str(q(results[k+'__L3'])),difference=str(q(results[k+'__L2'])-q(results[k+'__L3'])),policy_sha256=identity(sources[k]),network_sha256=load(A/'case_facts.json')['network_sha256'],certificates=[r['certificate_file'] for tag in ('L2','L3') for r in results[k+'__'+tag]['records']]) for k in ('DBDR_CELL','DBDR_T1')]
    atomic_json(B/'risk_order_reversal_certificate.json',dict(status='COUNTEREXAMPLE_TO_UNIFORM_L2_L3_ORDER',evidence=evidence_rows,common_environment='DB_DR_COMMON_DEMAND_ENVELOPE',common_budget='81081/20',same_material_N=3003,same_network_and_U0=True,new_solver_calls=0,proof='38 exact vector comparisons establish each selected risk attains its family min for any policy;two exact policies reverse these family minima',limitation='Does not certify expanded Cell L1 family or full-U0 worst identity'))
    text(B,'risk_order_reversal_certificate.md',f'''# 原U0两风险族的严格排序反例

共同环境S=C=F3003、W22、B4054.05，原正常供给与网络未改；两政策完整PRE已认证且均属于共同Full允许域。Cell3003费用3003，T13003费用3753.75，同量不等支出，但在同一预算上限和同一可行政策域内。

Cell：Q_L2={c2} < Q_L3={c3}；T1：Q_L2={t2} > Q_L3={t3}，差分别{c2-c3}、{t2-t3}。这是严格的配置依赖风险族排序翻转。38项有理容量逐期比较证明S3_LONG_GRADUAL分别弱支配本族另17条及NR，故这两个Q也等于各自风险族最小Q；不是只按名称挑两条有利场景。

反证：若L2族在整个共同政策域不比L3危险，则Cell对违反；若L3族在整个共同政策域不比L2危险，则T1对违反。因此两方向统一支配均被反例否定。不能推出所有政策都翻转，也不能把有限政策比较当新的全域支配定理。四个独立最优追索证书与固定政策SHA见JSON。无新增优化，非Batch3矩阵执行。

尚未认证扩展Cell的L1最小服务，因此这不是完整U0全局最坏族切换证明，更不是最优第一阶段集合改变的LEVEL4证据。原D0 T1/OEM/Full的55条并列结论不受影响。
''')
    # Preserve a failed *proof attempt*, without misclassifying it as a failed solve.
    r=results['DBDR_CELL__L2'];archive=Path(r['artifact_directory']);raw=gz(r['records'][0]['raw_file']);aliases=gz(archive/'variable_aliases.json.gz')['columns'];v={k:round(raw['snapshot']['values'][a]) for k,a in aliases.items()};prefix='post|L2_S3_LONG_GRADUAL|';used=[];total=0
    for period in range(61,75):total+=v[prefix+f'q|battery-supplier_prod|battery-supplier_inv|BEV|{period}'];used.append(total)
    limits=[dict(profile=p['name'],minimum_release_minus_original_cumulative_processing=min(int(F(a)*3003)-u for a,u in zip(p['release'],used))) for p in profiles if p['name'].startswith('L1_')]
    atomic_json(B/'static_witness_transfer_limit.json',dict(method='Attempt unchanged L2-optimal production/service witness with substituted L1 releases',source_raw_sha256=digest(r['records'][0]['raw_file']),checks=limits,status='NO_GENERAL_L1_TRANSFER_PROOF',failed_proof_checks=[r for r in limits if r['minimum_release_minus_original_cumulative_processing']<0],interpretation='This particular witness is not feasible for two L1 profiles;does not prove their optimalQ below854 and is not a model/solver failure',new_optimize_calls=0))


def verify_and_manifest(evidence):
    request=REQUEST.read_text(encoding='utf-8-sig');section=request.split('三十五、')[1].split('三十九、')[0]
    folders=re.findall(r'docs/(phase22_b0_[a-z0-9_]+)/',section);blocks=re.split(r'新建：',section)[1:]
    # File lists are delimited by four explicit directory headings.
    blocks=re.split(r'三十五、|三十六、|三十七、|三十八、',request)[1:5]
    required_files=[]
    for folder,block in zip(folders,blocks):
        for name in re.findall(r'^\s*\d+\.\s*([A-Za-z0-9_]+\.(?:md|csv|json))',block,re.M):
            path=ROOT/'docs'/folder/name
            if name!='delivery_verification.json':assert path.exists() and path.stat().st_size,path
            required_files.append(str(path.relative_to(ROOT)))
    assert len(set(required_files))==52,(len(required_files),folders)
    protected=rows(A/'protected_input_sha256.csv')
    for row in protected:assert digest(row['path'])==row['sha256'],row['path']
    run=Path(evidence['runroot']);checked=stages=0
    for path in run.glob('*.checkpoint.json'):
        e=load(path);p=e['payload'];assert e['sha256']==identity(p) and p['status']=='CERTIFIED'
        for artifact,h in p['artifact_sha256'].items():assert digest(artifact)==h,artifact
        checked+=1;stages+=len(p['records'])
    assert checked==21 and stages==54
    state=load(A/'run_identity.json')
    for p,h in (state['engineering_code']|state['frozen_files']).items():assert digest(ROOT/p)==h,p
    assert not load(A/'scoped_solver_authorization.json')['execution_authorized']
    assert not any(p.is_file() for p in Path(state['stage_root']).rglob('*'))
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==state['HEAD']
    phases=rows(A/'runtime_phase_events.csv');byphase=defaultdict(float)
    for row in phases:byphase[row['phase']]+=float(row['seconds'])
    timings=rows(A/'runtime_and_resource_statistics.csv')
    atomic_json(D/'execution_resource_summary.json',dict(new_calls=54,native_solver_Runtime_seconds=sum(float(r['native_Runtime']) for r in timings),wall_seconds=evidence['wall_seconds'],execution_wall_seconds=evidence['execution_wall_seconds'],peak_sampled_process_tree_RSS_bytes=max(s['RSS'] for s in evidence['samples']),minimum_sampled_available_RAM_bytes=min(s['available'] for s in evidence['samples']),sample_interval_seconds=.1,phase_seconds=dict(byphase),phase_caution='Nested instrumented phases overlap;do not add all categories into wall time',memory_limit_semantics='Gurobi1GB soft/2GB hard environment memory;not absolute OS process-tree ceiling',monitor_overhead_separate=None,checkpoint_serialization_overlap='checkpoint_atomic_write includes JSON serialization and fsync;both retained,not disjoint'))
    text(D,'execution_commands.md','''# 实际命令与关闭状态

本轮实际执行：
```powershell
python -B scripts/prepare_b0_operating_regime_pilot.py
python -B scripts/run_b0_operating_regime_pilot.py --execute-scoped-pilot
python -B scripts/report_b0_operating_regime_pilot.py
```
工作目录<REPOSITORY_ROOT>。当前授权已关闭；上述前两入口均拒绝已有任务域的隐式重跑，不作自动恢复。不要将记录命令当新授权。报告脚本只读既有证书，不调用求解器。
''')
    atomic_json(D/'delivery_verification.json',dict(program_status='PASS',required_files=52,protected_file_entries_verified=len(protected),certified_new_checkpoints=checked,certified_stage_records=stages,actual_new_optimize_calls=54,hard_cap=60,historical_Full_reference=1,historical_reoptimizations=0,unused_calls=6,failures=0,resource_exceptions=0,authorization_closed=True,ascii_staging_empty=True,ML_GNN_fits=0,formal_experiments=0,Batch3_executed=False,U_PARAM_implemented=False,U2_implemented=False,HEAD=state['HEAD'],scientific_claims_separate='research_route_decision.json',new_code=['src/prefab_b0_operating_regime/','scripts/prepare_b0_operating_regime_pilot.py','scripts/run_b0_operating_regime_pilot.py','scripts/report_b0_operating_regime_pilot.py','tests/test_b0_operating_regime.py']))
    files=[p for folder in (A,B,C,D,run) for p in folder.rglob('*') if p.is_file() and p.name!='sha256_manifest.csv']
    files.extend((ROOT/'src/prefab_b0_operating_regime').glob('*.py'));files.extend(ROOT/p for p in ('scripts/prepare_b0_operating_regime_pilot.py','scripts/run_b0_operating_regime_pilot.py','scripts/report_b0_operating_regime_pilot.py','tests/test_b0_operating_regime.py'))
    table(D,'sha256_manifest.csv',[dict(path=str(p.relative_to(ROOT)),sha256=digest(p)) for p in sorted(set(files))])
    print(json.dumps(dict(status='PASS',new_tasks=21,new_calls=54,protected_files=len(protected),sha_entries=len(set(files))),ensure_ascii=False))


if __name__=='__main__':main()


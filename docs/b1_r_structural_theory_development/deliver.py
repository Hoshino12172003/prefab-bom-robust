"""Generate research documents from proved identities and observed finite enumeration."""
import csv,hashlib,json,sys,copy
from fractions import Fraction as F
from itertools import product
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
def read(n):return json.loads((OUT/n).read_text(encoding='utf-8'))
def js(n,v):(OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def md(n,t):(OUT/n).write_text(t.strip()+'\n',encoding='utf-8')
def table(n,rr):
    with (OUT/n).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def main():
    summary=read('evidence/enumeration_summary.json');guard=read('evidence/protection.json');bom=read('evidence/bom_summary.json');assert summary['passed'] and guard['passed']
    md('research_baseline_and_scope.md',f'''# B1R-STRUCTURAL-20261206-V1
基线HEAD `{guard['baseline_HEAD']}`；分支 `{guard['branch']}`。既有跟踪修改保存在evidence/protection.json，未提交工作区不冒充冻结提交。PR17–21的实时身份见evidence/remote_PR_identity.json，均Draft未合并，21仍d028b004fabf0d158be4101f8451803b2daa0ad3。
仅限定BTO、PRE专用/净配额、有限情景、整数完整车辆履约。MTS、完整内生正常生产联排、DRO、AI、新分解和主目标后悔均不加入。旧T1阈值、T2资源证书、T3剩余工序公式从整改原件继承，不按聊天改定义。原35例包含预期不可行实例，不能称所有35例都有非零服务证书；历史221调用与T3八次精确Q认证不重跑。
理论继承：T1.01–14提供受限风险覆盖下费用/资源阈值和星型模型；T2.01–08是物料势、整数取整、cover及单商品条件投影；T3.01–03给转换中断、剩余需求、共同料与第三物料截断。本轮改变的是独立研究子类，增加显式运输/形成时间并研究固定用途；不改旧证明。旧T1单风险只允许一种产品交付，不能混同本轮两个产品均可消耗预成总成的子类。
企业预算不是公共预算。研究目的为库存配置，不是生产排程。原B0/U0与旧授权文件不改；新增初始化/optimize/ML均0，当前授权false。
''')
    md('automotive_bom_shared_structure_audit.md',f'''# 原汽车BOM共享结构
本轮直接复读原XLSB的products/BOM/demands，并按订单ID识别VIN，而不靠编号前缀。源SHA={bom['direct_source_sha256']}。非VIN物料{bom['materials']}，单位订单{bom['orders']}。逐物料原始BOM行号、直接VIN父件、非VIN父总成、下游订单覆盖在evidence/automotive_sharing.csv。
A类跨最终配置共享物料数={bom['A_shared']}；同一底层物料用于多个不同非VIN母总成的B类数={bom['B_shared']}。原始自身约定保留原件、不当制造环。B类判定针对实际记录，不能把总成被多个VIN采用说成底层料可加工多种专用总成。生产可行性还要operations/弧资格；BOM关系本身不证明逆向拆解。原案例未观察到的B类关系仅在独立设计实例中研究。
```mermaid
graph LR
  dedicated[原始专用底层组件] --> assembly[其实际非VIN母总成]
  assembly --> vinA[采用该总成的VIN配置A]
  assembly --> vinB[采用该总成的VIN配置B]
```
图是共享类型示意，具体ID由证据表给出；没有添加真实替代路径。独立机制图则为G→A_U/B_U→A_D/B_D，再与K齐套装车，明确不是改写原企业BOM。
''')
    md('minimal_multilevel_bom_formulation.md',r'''
# 最小可解析、多产品多层级模型
G在U；不可逆加工G→A_U或B_U，lead1；运输A_U→A_D、B_U→B_D，lead1；POST完整车A消耗A_D+K，B消耗B_D+K。K为D端正常配套库存，初始J；不计新增准备采购。两个产品需求d=2，release1，due3，最终装配lead0且按冻结子事件拓扑发生。G无正常库存、无POST新采购、没有额外保护料，所有新增G来自PRE购买。正常库存不受固定用途配额限制。

第一阶段终端政策 $x=(g,a,b,u,v)\in\mathbb Z_+^5$，分别为G_U、A_U、B_U、A_D、B_D。$N=g+a+b+u+v\le S=4$，$a+b+u+v\le K_{pre}=2$，$u+v\le F_{pre}=2$。W<1时全部专用量为0；W<2时u=v=0；g在W=0也可购得。这是本子网络自由时间、零持有费且日容量不紧于总配额时的精确投影，不是任意BOM投影。

$$C(x)=N+p(a+b+u+v)+t(u+v)\le B.\tag{S.01}$$
采购每G一次，加工增量每总成一次，运输增量每前置件一次；不再收末端总成总价值。基准p=t=1，持有/管道费0均为明确设计控制，不是企业零费事实。

POST用$z_A,z_B$表示从保护G转换的数量，$t_A,t_B$表示U到D的运输。所有转换在日1开始、日2完成，运输在日2发运、日3到达。只有一个有效运输日，总能力F。$z_A+z_B\le g$、$z_i\le H_i$；$t_A\le a+z_A,t_B\le b+z_B,t_A+t_B\le F$；$y_A\le u+t_A,y_B\le v+t_B$，$y_i\le d$、$y_A+y_B\le J$。Q为这些整数约束下最大$y_A+y_B$。允许弃用资源、保留库存，未删除超需求准备。

风险A为$(H_A,H_B)=(0,H)$，风险B为$(H,0)$；正常匹配场景$(H,H)$。本解析目录只覆盖L2及运输/配套水平敏感性；不能声称已证明所有L1–L3组合。扩展候选另显式加入未来S采购和D启动风险，先做schema检查。

Fixed-use加统一非预见配额$\ell_A+\ell_B\le g$、$z_i\le\ell_i$。只标记准备G；正常K、已成总成及其他合法流不受限。固定物理比较先固定完整PRE轨迹，再在风险前统一选最好的ℓ；不能逐风险换ℓ。重新优化比较允许x各自选择，但不改B/S/W/能力/风险。

形成证明：在−2购u+v并加工，−1完成后运输；在−1购a+b并加工，0完成；0购g。每日采购不超过4，总加工不超过2，总PRE运输不超过2，故可完成。所有事件物料平衡及非负检查见canonical_PRE_trajectories.json。PRE无正常K，揭示后共同库容同时计K与保护料，容量8足以容纳最多4+4；库存被装配消耗后不再计数。在制/在途不冒充到位库存。上述轨迹只是每个终端政策的一个可行代表；零时间费用下保持Q/成本的投影充分，非零持有费下不能直接套用。
''')
    md('t1_flexibility_commitment_theory.md',r'''
# T1扩展：严格灵活性与库存形态费用阈值
编号为新研究S-T1，不覆盖原T1。数学PROVED和原创性分列。

**S-T1.1（严格条件，PROVED；STRUCTURAL_EXTENSION/NOVELTY_UNKNOWN）**。固定物理政策$(g,0,0,0,0)$，两风险分别只允许A或B转换，单品需求d，相同有效H、F、J，整数。令$c=\min(H,F,J,d)$。则
$$V_{ad}=\min(g,c),\quad V_{fix}=\min(\lfloor g/2\rfloor,c).\tag{S.02}$$
证明：每风险只能交对应产品，故adaptive上界min(g,c)，分配全部G给可用路线达到；fixed目标至少v要求ℓ_A、ℓ_B各至少v，且总≤g，故v≤floor(g/2)，平衡配额达到。严格正值充要条件为min(g,c)>min(floor(g/2),c)。c=0，或c≤floor(g/2)，灵活性价值为0。有限K不足时不能通过改变正常K分配制造价值。

**S-T1.2（资源/费用阈值，PROVED；结构特例，原创性UNKNOWN）**。禁止前置u=v=0；单位G转换、对称d/H，运输和K配套充分到目标v，正取得费1、加工增量p≥0，无时间费用且W足够。准备总加工K、取得上限S。定义
$$k_{min}(v)=\max\{0,v-H,2(v-d)_+\}.\tag{S.03}$$
达到最坏服务v的充要条件为 $v\le\min(S,F,J,2d)$ 且 $k_{min}(v)\le\min(v,K)$；最低费用
$$C_{min}(v)=v+p\,k_{min}(v).\tag{S.04}$$
证明：固定已成总数k=a+b，最好的分配使max(a,b)=ceil(k/2)。两风险剩余可增加的最小量=min(g,H,d−ceil(k/2))，故最佳V为min(F,J,k+min(...))。删除多余量可取k≤v、g=v−k；目标要求v−k≤H及v−floor(k/2)≤d，后者等价k≥2(v−d)_+。总取得v、加工k，p≥0时取最小可行k。逆向以平衡a,b和g构造达到目标，故必要/充分和费用都成立。零p时存在一整个最小数量等费用区间，不能强制唯一解。所有删除论证依赖没有额外生产下界、处置义务、费用非负和配套充分。

严格混合：若0<k_min(v)<v、p>0且K< v，则纯已成总成不能达到v、纯G也因H/d截断不能达到v，而最小费用政策同时g>0、k>0。例d=2,H=1,K=2,S≥3,F,J≥3,v=3，需k2、g1、B≥3+2p。纯G受H1限制；纯T1总成和纯OEM总成都受准备加工配额2限制，故单一形态均不能达到3。evidence/mixed_vs_single_complete_boundary.csv保留B5、p=t1、F/J各0..4的全部25项比较，而非只保留严格增益点。这里预算、加工能力与需求配套共同决定门槛。H=0时必须k=v；W<1时K_eff=0；W足以形成但成本不可靠时只能作条件性阈值。

**S-T1.3（一般BOM系数/产品数，PROVED；受限星型）**。固定G-only政策，风险j仅允许产品j转换，每辆耗r_j整数G，独立可达瓶颈c_j。Adaptive可保证v当且仅当r_j v≤g且v≤c_j对每j成立；fixed要求 $v\sum_jr_j\le g$ 且v≤min c_j。证明分别给每个风险分配全部G、以及预先给每产品r_jv额度；互斥实现并不在同一场景重复使用G。一般同时多产品可用或共同加工资源时不得用每产品独立min重复分配。

成本异质、联产、损耗、非单位r、正暴露费、不同截止期或多运输机会时，S.03–04不直接推广；n产品G-only条件不是一般库存最优闭式。均需完整守恒/形成域重新推导。
''')
    md('t2_resource_bound_support.md',r'''
# T2作为机制解释而非新算法
继承原T2.01–08；不重命名LP对偶、CG取整、cover。新子类每场景都有 $Q\le\min(2d,J,u+v+F,g+a+b+u+v)$，再加按产品的需求/残余转换界。这是经典物料、运输和齐套约束的直接推论，对已完整展开的LP通常冗余。
多级配方叶嵌入量只能给势上界，不能把专用A中含G的物理价值当作可拆给B的自由G。联产每个输出重复分配完整输入势会失效。原三产品组件三角 $(A需要m1,m3;B需要m1,m2;C需要m2,m3)$ 的clique/CG界将LP1.5降到1，是KNOWN_RESULT而不是本轮新割。
在本子类u=v=0，第三物料J或运输F低于两风险较小的原服务时，风险差异被共同截断。增加G若不能提高H或突破J/F，Q不增加；提前加工若所有产品仍缺K，也无服务增益。这解释库存边际收益0，但不证明一般价值函数次模/超模。
反例：两种齐套输入各需1，服务f(x1,x2)=min(x1,x2)，第一种在另一种为0时边际0、另一种为1时边际1，违反一般次模递减收益；可替代路径f=min(1,x1+x2)又违反普遍严格互补。新增非经典强化界数=0，无分离器或算法贡献。
''')
    md('t3_risk_criticality_migration_theory.md',r'''
# T3扩展：物理剩余作业与截断
原四个固定政策认证的Q向量(2,3)/(3,2)/(1,1)/(2,2)保留。原JSON无NR场景，见上一轮T3_frozen_comparison_conditions.json；因此不为历史四政策补造Q0或实际损失。本轮匹配NR仅针对新独立子模型，由同一g/a/b/u/v、预算、BOM、初始K和能力上界给出。没有重跑原八次Q认证。

**S-T3.1（PROVED；DIRECT_COROLLARY）**。u=v=0，a,b≤d，原转换式 $q_A=a+b+\min(g,H,d-b)$、$q_B=a+b+\min(g,H,d-a)$。加入共同运输F及配套J后
$$Q_A=\min(F,J,q_A),\quad Q_B=\min(F,J,q_B).\tag{S.05}$$
证明：生产/需求/运输/配套分别给上界；只有一个运输日且无其他配套下界，可把任一可服务完整车辆子集减到共同上限，所以上界可达。若不允许自由少交、历史强制到货溢库、资源跨日占用或活动配方变化，此截断公式不再自动成立。

**S-T3.2（PROVED；条件性充分/必要）**。q_A<q_B时严格排序保留当且仅当min(F,J)>q_A；否则并列。两政策相反原排序都满足该阈值，才得到严格翻转。共同料遮蔽条件g≤min(H,d−a,d−b)给q_A=q_B；G增加到残余需求/工序不再同时被截断时可能显露差异，不是风险更严重。

匹配见证：g1、a0b2与a2b0，H1、d2、W≥1、F=J=4、p=t1均cost5，保护量3，PRE加工2。同一风险强度和正常条件下Q=(2,3)/(3,2)，各自Q0=3，损失=(1,0)/(0,1)。F或J降到2，两政策都(2,2)，翻转消失。balanced a1b1同费用给(3,3)，因此固定政策翻转并不证明这些翻转政策是鲁棒最优。

S.03的v3门槛恰要求平衡已成库存2与G1；这解释原偏置政策为何在相同取得/加工资源下丢失一辆服务。它是T1选择与T3残余需求的同一min结构，不是已证明“风险排序迁移必然引起最优政策切换”。完整运输/配套边界格保留所有负例及正例见rank_boundary_complete_grid.csv，未用不匹配NR作损失。

本轮没有证明同预算最优政策必然发生严格风险身份切换；该更强主张维持NOT_SUPPORTED。最优位置切换见单独命题S-I1，改变的是外生运输有效能力，不能把它当作内生排序变化的因果证据。
''')
    md('integrated_decision_mechanism.md',r'''
# 同一结构的阈值、关键性与位置选择
形成域→承诺程度→风险后残余工序→共享/配套瓶颈→服务向量→鲁棒解集，是统一解释链。S.03–04明确v3需要k2与G1，S.05明确这种混合也可消除偏置政策的风险不平衡；但共同运输/配套若先截断至2，严格翻转不会传到最优政策选择。

**S-I1：同预算最优位置集合切换（PROVED；STRUCTURAL_EXTENSION，NOVELTY_UNKNOWN）**。d2,H1,J4,S4,Kpre2,Fpre2,W2,p=t1,B4，比较两个独立实例F=1与F=2，仅改变POST有效运输量。前者SC最优为G1+A_D1或G1+B_D1，V2,C4；后者为G1+A_U1或G1+B_U1，V2,C3。最优前置量集合分别{1}与{0}，不是单个任意代表。
证明：F1时无前置最多1；要交2至少前置1且再有一单位可用物料，取得费≥2、前置加工运输≥2，故C≥4，上述构造达到2。若要服务3，须至少前置2且总物料≥3，费用≥3+2+2=7>B，故V≤2。F2时要服务2且不加工不前置，则G-only由H1限为1；最少取得2并至少加工1，故C≥3，上游1+G1达到2；要服务3需按S.03至少加工2、取得3，C≥5>B。任何前置政策服务2的成本至少4，所以全部SC最优前置0。证毕。
此命题解释运输和加工形成条件怎样决定位置，而不是“库存放得更下游总更好”。W1下F1不能形成D库存，最坏服务退至1，说明准备窗口与运输风险耦合。F1/F2最优政策本身两风险均并列，因此不能冒充“严格风险排序迁移诱发最优位置切换”的定理。新颖性必须与共同性、库存定位/备援容量文献继续比较。
''')
    md('theorem_proofs_and_assumptions.md',r'''
# 命题状态、完整证明入口与适用域
本轮5组有独立证明的条件性结果：S-T1.1严格物理灵活性、S-T1.2费用/资源/需求联合阈值、S-T1.3整数BOM星型配额、S-T3.1/2共同瓶颈截断（合为一组）、S-I1最优位置集合切换。完整构造/上下界证明分别在t1、t3和integrated文件；PROVED不表示原创。继承原T1-P1–5、T2-P1–5、T3-P1–5不计本轮新结果数。
共同假设：有限整数单位订单；固定风险目录；全揭示后追索；非负费用；可自由少生产/少交；无额外强制交付下界；PRE专用配额且同日能力≥总额；单位无损不可逆转换（S-T1.3除外）；单有效POST发运日；订单/配套同截止；无不可行仓储；正常/保护库存不重计。每个结果还保留各自附加假设。
全PRE轨迹在两个用途对照中保持同一 canonical_PRE_trajectories.json，配额在观察风险前统一选择，正常K不着色。精确投影只因自由时序、零持有/管道费及平坦PRE能力成立；正持有费、异质lead、跨日期容量拥挤需回到事件模型。
有限枚举用于核验公式和边界，不代替这些证明。一般BOM、非单位多投入、多产品同时使用G、异质费用/订单时间均不自动适用S.03。新非经典T2不等式、一般次模性、最优风险身份迁移统一定理均未证明。NOVELTY_UNKNOWN不能升级为首创。
''')
    counters=[('CE1','g2,H0','adaptive=fixed=0','共享存在不保证正价值'),('CE2','g2,H2,F2,J1','adaptive=fixed=1','共同配套截断灵活性'),('CE3','W0,Kpre2','只能保留G，专用库存不可形成','总配额不能代替形成时间'),('CE4','g1,a0,b2 与 g1,a2,b0; F=J4','固定政策翻转但balanced同成本更优','翻转不等于最优策略切换'),('CE5','F=2或J=2','上述翻转被截断','风险位置不同不保证排序不同'),('CE6','rB=2,g1','不能转换一辆B','非单位BOM不能照用单位式'),('CE7','正常G1、保护G0、A路线/H/F/J/d均1、保护用途额度0','正常G合法转换可交1；若错误限制全部转换为0则交0（手算扩展反例，非主实例）','只有受保护G可被用途配额限制'),('CE8','两投入齐套min(x1,x2)','边际收益可增加','一般次模性失败')]
    table('theorem_counterexample_register.csv',[dict(id=i,conditions=c,result=r,refuted_general_claim=m,status='COUNTEREXAMPLE',scope='INDEPENDENT_SYNTHETIC_OR_HAND_DERIVATION') for i,c,r,m in counters])
    old=rows(ROOT/'docs/b1_r_integrated_research_audit/core_literature_matrix.csv')
    table('targeted_literature_search_log.csv',[dict(source_id=r['source_id'],title=r['title'],doi=r['doi'],official_url=r['url'],search_date='2026-12-06',action='TARGETED_PUBLISHER_AUTHOR_SEARCH' if r['source_id'] in ['DECROIX13','MA02','SAWIK21'] else 'EXISTING_ORIGINAL_TARGETED_SECTION_REVIEW' if r['source_id'] in ['COMMON04','POM21'] else 'RAW_DATA_REVIEW_EXISTING_PAPER_RECONSTRUCTION_ONLY' if r['source_id']=='Q21' else 'INHERITED_BIBLIOGRAPHIC_INVENTORY_NOT_NEW_FULLTEXT_REVIEW',result='ABSTRACT_OR_PARTIAL_NO_NEW_FULLTEXT' if r['source_id'] not in ['COMMON04','POM21','Q21'] else 'EXISTING_SOURCE_REUSED',forbidden_inference='NO_ABSENCE_OR_NOVELTY_CLAIM_FROM_MISSING_TEXT') for r in old])
    table('missing_fulltext_acquisition_list.csv',[dict(source_id=r['source_id'],title=r['title'],authors=r['authors'],year=r['year'],journal=r['journal'],doi=r['doi'],legal_url=r['url'],needed_sections='model/parameter construction/theorems/proofs/numerical design',impact='May subsume threshold/commonality/risk-position interpretation; novelty remains UNKNOWN',status='MANUAL_LEGAL_ACCESS_REQUIRED') for r in old if r['source_id'] in ['DECROIX13','MA02','SAWIK21','FORD15','FORD22','CIE24','EJOR26']])
    methods=[('COMMON04','pp420–423 §2 Eq1–5 Properties1–6','需求分布/毛利/投入成本定义共同性阈值；不提供本企业费率','共同组件与配套投入的灵活性一般价值已覆盖；不能直接继承本有限形成/运输阈值'),('POM21','authorPDF9 Table1; PDF17 Eq9–12; PDF24 Figure5; PDF26–27 Theorems3–4','归一化需求μ1；数值β0.2、αu=αd=0.01、hu0.4、hd1、p140为原文研究设定/敏感性','不移植概率、无限正常容量、零lead或制药费用到汽车；仅借鉴量纲归一化与阈值两侧敏感性'),('Q21','原公开XLSB BOM/arcs/capacity/initial表；原重构Eq1–17','实际读原表，不把70/490示意与294/2058工作簿混成同一实例','原论文主文此轮未新取得；来源版本差异保留'),('DECROIX13','publisher abstract only DOI10.1287/mnsc.1120.1660','UNKNOWN，不能推定其参数值','一般装配中断/基库存与归约可能覆盖部分T2/T3解释'),('MA02','publisher preview §2–6; DOI10.1016/S0377-2217(01)00314-9','全文参数构造UNKNOWN','共享及延迟差异化已知；lead与配套效应需全文比较'),('SAWIK21','publisher snippets; DOI10.1016/j.omega.2020.102267','全文数值UNKNOWN，不把摘要hypothetical映射成具体费率','多层缓解库存和服务风险已研究；具体命题未排除')]
    table('closest_paper_theorem_comparison.csv',[dict(source_id=i,location=l,parameter_method=m,overlap_and_remaining_difference=d,fulltext_limit='TARGETED_EXISTING_FULLTEXT' if i in ['COMMON04','POM21'] else 'PARTIAL_OR_MISSING') for i,l,m,d in methods])
    md('parameter_construction_method_review.md','''# 参数构造方法实读
阅读轴：literature-review / 既有全文目标段落与缺失主文分开 / general / equations+parameters / deep。使用ieee-paper-reader来源边界；本轮未新取得完整竞争论文，NEW_FULLTEXT_REVIEW_COUNT按“新增全文”计0。COMMON04及POM21既有原件实际重读的定位和值见closest_paper_theorem_comparison.csv；不是再次声称六份均逐式全文完成。
COMMON04以投入成本/产品价值及需求分布推阈值；POM21先列完整量纲、归一化需求，再用原文研究参数检验近似和位置阈值。借鉴的是构造流程，不复制25美元工资或p140作为本案例加工/缺货费用。Q21物料系数、订单、能力和lead直接用原件；缺失释放、准备配额及费用不能借摘要补数。
本机制数值以最小整数量纲确定：每单位完整订单需一套G及K；总需求4给S上界4及运输边界0..4；Kpre/Fpre2刻画无法事前形成全部需求的资源水平；W0/1/2来自路径lead1+1；费用p/t的0与1分别是无增量对照与同参考取得费水平，均为设计而非行业比例。主格F0..2研究紧运输；另完整物理边界格F/J0..4核验截断，明确两格身份，不只挑F3正例。原汽车20/21/22只适用于其20+1+1实际路径，不能套到本G直接可取得实例。
没有将无法获得的DECROIX13、MA02、SAWIK21或Ford正文参数做推断。其合法人工补充清单继续开放；没有由于访问失败认定新颖性。
''')
    # Every leaf has an explicit identifier/quantity unit and design provenance; no arbitrary paper attribution.
    evid=[];derive=[]
    def flatten(v,path=''):
        if isinstance(v,dict):
            for k,x in v.items():yield from flatten(x,path+'/'+k)
        elif isinstance(v,list):
            for i,x in enumerate(v):yield from flatten(x,path+'/'+str(i))
        else:yield path,v
    for file in ['parameterized_bom_candidate.json','generalized_bom_candidate.json']:
        config=read(file)
        for path,value in flatten(config['instance']):
            numeric=type(value) is int or isinstance(value,str) and value.replace('/','').isdigit()
            unit='normalized_G_kit_cost/(item*day)' if path.endswith(('/holding_cost','/pipeline_cost')) else 'normalized_G_kit_cost/activity_batch' if path.endswith('/cost') else 'normalized_G_kit_cost' if path.endswith('/budget') else 'day' if any(k in path for k in ['/lead','/W','/H','/release','/due']) else 'item/activity_batch' if '/inputs/' in path or '/outputs/' in path else 'volume/item' if path.endswith('/volume') else 'volume' if path.startswith('/nodes/') and numeric else 'item_or_activity_resource_unit' if numeric else 'ID_OR_QUALIFICATION_OR_METADATA'
            formula='initial + sum(output_coefficient * max_batch * permitted_start_days)' if path.endswith('/bound') else 'declared design factor; see minimal_multilevel_bom_formulation and frozen grid'
            evid.append(dict(parameter_id=file+':'+path,symbol=path,value=json.dumps(value,ensure_ascii=False),unit=unit,source_type='DERIVED' if path.endswith('/bound') else 'EXPERIMENTAL_DESIGN',doi_or_URL='NOT_A_BORROWED_INDUSTRY_VALUE',original_location='research.py:candidates',original_sha256=sha(OUT/'research.py'),derivation_formula=formula,applicability=file,baseline=json.dumps(value,ensure_ascii=False),range='see parameter_sensitivity_design.csv; qualifications frozen',design_reason='minimum integer multi-product graph and resource-limited controls',sensitivity='mandatory for nonstructural numeric design factors',validation_status='SCHEMA_PASS_NOT_EMPIRICAL_CALIBRATION'))
    table('parameter_evidence_register.csv',evid)
    for name,formula,unit,scope in [('W','processing1 + transportation1 => downstream boundary2','day','mechanism only; raw car path20/21/22 separate'),('B_ref','2 G purchase + 2 processing =4','normalized kit cost','feasible two-upstream reference; generalized uses A and C'),('budget','beta3/2 * B_ref4 =6','normalized kit cost','not enterprise money'),('Cpre','2 activity batches dedicated','batch','not real spare normal capacity'),('source_bound','4 PRE G; generalized +5 future =>9 physical G; loose schema gross outer box separately','item','no free supply'),('cost','purchase*N + processing*k + transport*forward; holding/pipeline baseline0','normalized kit cost','no terminal value double charging')]:derive.append(dict(parameter=name,formula=formula,unit=unit,scope=scope,source='EXPLICIT_DESIGN_OR_PHYSICAL_DERIVATION',status='DERIVATION_CHECKED'))
    table('parameter_derivation_register.csv',derive)
    md('p0_targeted_resolution_report.md','''# 针对性关闭，不重统139族
37个原BLOCK及32个CONDITIONAL逐族继承映射见evidence/targeted_block_family_resolution.csv。参数化案例用独立数值配置关闭其所需的释放、资格、日历、容量、费用、预算、上界及风险数组；这不是关闭真实企业BLOCK。原139族分类和172819单元格不重新机械统计。
机制订单release1/due3、UPPER空正常计划、PRE专用配额、K正常库存、体积1及库容8均有明确设计记录；schema要求的更松gross变量界按活动max_batch×允许日期严格计算。第一次候选schema检查拒绝了过紧G.bound，修正独立候选为gross外盒；冻结schema与实际供给/费用未改。该检查失败作为设计验证过程记录，不修改35例答案。实际汽车保留来源结构、原始库存/历史流/能力；以原始日60为重编号基点，release=max(1,source_due−60−1)为设计补丁，绝非企业观测。
汽车费用、预算、未来供给量、共同体积/库容、准备资源及资源级风险仍NULL。相关候选不能实例化成可求解正式汽车模型，REAL_CASE准入仍BLOCK；机制候选数值完整但通用三产品结论/数值认证仍CONDITIONAL。参数设置可追溯不等于实证校准完成。
''')
    md('economic_parameter_configuration.md','''# 统一费用合同
FLOW_INCREMENTAL_NO_TERMINAL_VALUE：PRE buy每G1，PRE加工每批1，PRE运输每批1。G的1是本机制通用完整输入单位的参考取得费，不是单个真实Cell、更不是未经转换的10/6/4套组价格。已成总成只通过采购+增量加工形成，前置再加运输，不额外收1+p或1+p+t的终端价值。节点h和pipeline费均0为基准控制；正值{1/4}仅作后续敏感性设计，S.03投影费用式对正暴露成本不直接有效。
Bref4来自真实可形成的A_U1+B_U1（双产品）或A_U1+C_U1（三产品、B耗G2）；W2，PRE生产2，购买2，费用4。B6=3/2Bref4；beta不是企业预算比例估计。完整预算格0/2/4/6覆盖零、紧、参考和放松设计；没有根据优化结果选择。所有财务归一化仅解决计价，不证明未知加工运输比例在行业为1。
''')
    # Generate independent pressure trajectories from numeric instance; not change frozen schema/U0.
    large=read('generalized_bom_candidate.json')['instance'];catalog=[]
    from fractions import Fraction
    for layer,resource in [('L1','source'),('L2','processA'),('L3','ship')]:
        for start,duration,severity,recovery in product([1,2],[1,2],['1/4','1/2','1'],['ABRUPT','LINEAR_ONE_DAY']):
            w=copy.deepcopy(large['scenarios'][0]);w['id']=f'{layer}_{start}_{duration}_{severity.replace("/","-")}_{recovery}'
            for day in range(1,large['H']+1):
                loss=Fraction(severity) if start<=day<start+duration else Fraction(severity)/2 if day==start+duration and recovery=='LINEAR_ONE_DAY' else Fraction(0)
                w['capacity'][resource][str(day)]=str(Fraction(large['scenarios'][0]['capacity'][resource][str(day)])*(1-loss))
            catalog.append(dict(layer=layer,onset=start,duration=duration,severity=severity,recovery=recovery,scenario=w,source_type='EXPERIMENTAL_DESIGN_PRESSURE_TEST',warning='integer capacity can alias light/moderate levels; no activation requirement'))
    js('evidence/risk_factorial_catalog.json',catalog)
    md('risk_trajectory_configuration.md','''# 独立风险接口与轨迹
最小解析目录是对称L2：processA或processB在唯一有效POST加工日1不可用，另一条H1；不限制已成总成的最终装配。匹配NR保留两条H1。未来采购为0，故不伪造一个有效的L1风险。
三产品完整数值候选显式有未来buy（S，按完成日）、生产P、运输D（按启动日）。候选包括NR、逐工艺全损、运输全损、未来供给全损；锁定批次为空、历史流为空，因此没有悄悄混入旧U0累计放行或历史延迟。本轮L1是未来供给接口，不把它重解释成旧Phase2.2预置料L1。
附加72条因子轨迹为3资源层×onset{1,2}×duration{1,2}×severity{1/4,1/2,1}×recovery{立即恢复,一日半损恢复}，全在观察这些轨迹Q前按规则生成，非实测严重度。名义cap乘1−loss；保持单位、资源映射和期间。整数批量下不同小数RHS可能有同一可行整数域，尤其源cap1；不把轻/中命名当成已经有三档服务差异。主候选目录不自动扩大到72条，避免无授权规模膨胀。
三产品候选另含COMMON_RELEASE_CONTROL_LOSS：一个设计的共同控制源同时令未来采购source、processA和ship在其日历内全损，是共同源—S/P/D映射的显式压力轨迹，不是三个独立事件概率相乘；未加入双产品主解析目录，也没有对其求解或推断风险激活。Gamma不是schema原生字段，未启用，也不解释为概率。组合目录须保存别名和全RHS去重，此处不声称已校准共同风险。
''')
    factors=[dict(factor=k,levels=json.dumps(v),unit='day' if k=='W' else 'normalized cost' if k in ['B','p','t'] else 'complete-unit equivalent',basis='full small integer grid; structural boundaries or zero/equal-reference-cost controls',scope='MAIN_PREDECLARED_1728_GRID') for k,v in __import__('research').GRID.items()]
    factors.extend([dict(factor='F/J rank boundary',levels='0,1,2,3,4',unit='complete-unit equivalent',basis='0..total demand4; separate full structural boundary check, not favorable-case selection',scope='FIXED_POLICY_RANK_GRID'),dict(factor='positive holding/pipeline',levels='0,1/4',unit='reference cost/item/day',basis='independent sensitivity, not industry rate; re-solve time trajectories required',scope='FUTURE_PROTOCOL_ONLY')]);table('parameter_sensitivity_design.csv',factors)
    sys.path.insert(0,str(ROOT/'src'));from prefab_b1_p1.direct import build_direct
    stats={}
    for file in ['parameterized_bom_candidate.json','generalized_bom_candidate.json']:stats[file]=build_direct(read(file)['instance']).statistics()
    js('evidence/static_model_statistics.json',stats)
    md('parameter_validation_report.md',f'''# 无求解器验证
双/三产品候选均实际调用冻结validate_instance，通过严格缺字段、资格、资源日历、单位域及gross有限界检查。实际静态编译矩阵规模见static_model_statistics.json；没有创建Gurobi环境。{len(evid)}个实例标量/标识叶路径逐项登记来源（标识与数值单位分开），不把全部字段当独立经验估计。
双产品51个终端物理政策都有完整canonical PRE事件证据；所有物料余额非负、加工完成及运输到达不晚于0、无重复用G。基准费用<=6的政策单独标识；主格逐场景全可行政策共{summary['policy_context_checks']}条记录。{summary['independent_brute_recourse_checks']}项POST服务值由不同六维暴力交付枚举交叉检验；{summary['threshold_checks']}项解析目标费用与枚举相符。一般三产品只做schema/静态检查，未冒称已枚举全部或认证最优。
原始汽车配置保留NULL并标BLOCK，未为形式完整补造。物理有效性成立于明确设计假设，零持有费与单有效发运日不是企业观测。
''')
    theoremrows=[]
    for tid,scope,classification,comparison in [('S-T1.1','fixed G-only, exclusive remaining routes','STRUCTURAL_EXTENSION','COMMON04 Properties1–6; general allocation value KNOWN'),('S-T1.2','symmetric unit-conversion, no downstream-preposition, zero time cost','STRUCTURAL_EXTENSION','old T1 different risk coverage; min-plus resource allocation known; exact threshold marginal novelty UNKNOWN'),('S-T1.3','mutually exclusive surviving product, integer r_j','DIRECT_COROLLARY','commonality quota allocation/pigeonhole'),('S-T3.1/2','single transport cut and common kit, downward closed delivery','DIRECT_COROLLARY','old T3 truncation extended to transportation'),('S-I1','two explicit same-budget instances differing only F','STRUCTURAL_EXTENSION','POM21 inventory/capacity positioning; COMMON04; full competing papers still missing')]:
        theoremrows.append(dict(theorem_id=tid,proof_status='PROVED_CONDITIONAL_CLASS',classification=classification,scope=scope,closest_prior=comparison,novelty='NOVELTY_UNKNOWN',counterexamples='theorem_counterexample_register.csv',new_management_scope='conditional configuration mechanism, no enterprise savings claim',missing_proof='general network/mixed timing/cost extension; literature priority validation',recommendation='retain conditionally; no first-ever claim'))
    table('theorem_novelty_audit.csv',theoremrows)
    contributions=[dict(id='C1',claim='Finite formed BTO protection',classification='APPLICATION_EXTENSION',recommendation='retain modeling scope without normal-PRE scheduling claim'),dict(id='C2',claim='Residual conversion plus kit/transport thresholds',classification='STRUCTURAL_EXTENSION',recommendation='core conditional candidate; originality UNKNOWN'),dict(id='C3',claim='Risk criticality and optimal position connection',classification='NOVELTY_UNKNOWN',recommendation='retain restricted mechanism; strict optimal-risk-switch unproved'),dict(id='T2',claim='New general BOM cuts',classification='NOT_SUPPORTED',recommendation='mathematical support only'),dict(id='M3',claim='New regret method',classification='NOT_SUPPORTED',recommendation='auxiliary only')]
    table('revised_contribution_boundary.csv',contributions)
    md('integrated_research_gap.md','''# 收敛后的边际贡献
已知：共享可分配、提前专用化会锁用途、下游库存绕过上游风险、共同配套造成互补、min截断及Pareto/后悔均不是一般新理论。独立贡献候选只保留：在明确可形成域、有限残余加工及运输/齐套下，严格灵活性条件和带整数平衡项2(v−d)+的费用—资源阈值，以及全最优位置集合切换的有限结构解释。
本轮有可证明的条件性结果和真实有限枚举；没有证明一般BOM次模/超模、一般新割、所有风险排序变化都会引起最优政策改变，也未排除DeCroix/Ma/Sawik/Ford主文覆盖。不能以研究机制多或未同时考虑全部因素作为新颖性证据。
T1与T3共享同一残余需求min结构，并有同预算位置集合变化见证，但更强“内生风险排序翻转导致最优政策切换”尚未成立。该限制应写进主论文，而非用单个返回解遮掩。
''')
    calls=[]
    from research import POLICIES,reachable,cost,values
    for i,label in enumerate(['BASE_W2','WINDOW_W1','NO_POST_PROCESS','TRANSPORT_F0','TRANSPORT_F1','NO_COMMON_KIT'],1):
        W,H,trans,J={'BASE_W2':(2,1,2,4),'WINDOW_W1':(1,1,2,4),'NO_POST_PROCESS':(2,0,2,4),'TRANSPORT_F0':(2,1,0,4),'TRANSPORT_F1':(2,1,1,4),'NO_COMMON_KIT':(2,1,2,0)}[label]
        pp=[x for x in POLICIES if reachable(x,W) and cost(x,1,1)<=6];V=max(min(values(x,H,trans,J)) for x in pp);C=min(cost(x,1,1) for x in pp if min(values(x,H,trans,J))==V)
        for layer in ['PRIMARY_SERVICE','SECONDARY_COST_AFTER_CERTIFIED_SERVICE_LOCK']:calls.append(dict(call_id=f'S3-{i:02d}-{layer}',candidate=label,W=W,H_effective=H,F=trans,J=J,B=6,source='parameterized_bom_candidate.json with explicit independent patch',objective=layer,expected_value=V if layer=='PRIMARY_SERVICE' else C,maximum_calls=1,independent_reference='complete endpoint and POST enumeration, derived before any solver calls',stop='identity/residual/expectation mismatch or uncertified result',authorization=False))
    table('minimal_pilot_call_manifest.csv',calls)
    md('minimal_pilot_protocol.md','''# 下一阶段最小必要数值协议（未授权）
主候选只取双产品。六个任务：原W2；W1（同步裁剪PRE日历）；POST加工0；POST运输0；POST有效运输1；共同配套初始0。各服务层一次、已精确认证服务锁定后费用层一次，上限12次optimize。每任务必须在独立配置中明确patch及模型hash并由枚举预先导出V/C及全政策范围，再请求授权；当前调用表不是可直接执行的签名授权。
F1检验形成与窗口；F2/7形态和位置；F3目前用完整有限枚举给固定/灵活用途对照，Gurobi未来不得全局限制正常物料，固定PRE与配额需独立接口验收，不列入本12次；F4/5无共享/层级消融须保需求与资源口径，属于后续补充，不为凑实验强加当前调用；F6用固定策略精确Q及匹配NR，未授权另算；F8正持有/管道费会破坏简单费用投影，先独立验证事件账；F9真实汽车BLOCK；F10后悔辅助可由已认证同资源Q计算，不新增主目标。
拟议资源：单worker、Threads1、Seed0、TimeLimit60s、MIPGap0、MIPGapAbs0、FeasibilityTol/IntFeasTol1e-9；SoftMemLimit1GB、MemLimit2GB仅Gurobi环境，非OS进程保证。求解器具体版本/许可/代码及配置hash、完整PRE固定向量、日志可写性和独立授权记录均需下一轮冻结；当前execution_authorized=false。原35例/213协议不复用本调用额度。
OPTIMAL、objective=bound、gap0、精确有理矩阵残差0、物料/时间/库容/预算/非预见性及独立V/C同时匹配才认证；INFEASIBLE必须独立可行性证书且服务NULL，超时/内存限/UNKNOWN保留并立即停止后续调用，不修改预期答案、不提时限重试。原始日志、结果、参数、MPS和SHA逐调用保存，额外重试也需额度。此轮没有runner/新分解算法，没有实际求解。
''')
    md('recommended_paper_structure.md','''# 路线B条件性保留
主文建议：BTO物理库存形成→严格共享/承诺条件→有限加工/齐套费用阈值→风险截断及最优位置集合→小型参数化验证。C1为应用/结构模型扩展；C2为受限结构理论候选；C3不预设完整原创性，风险排序机制可并入C2而非硬保三个贡献。T2数学基础，后悔附录；不选路线C主线。若全文排查显示阈值已有直接覆盖，应缩回路线A或进一步缩小管理问题，不把已投入工作当创新证据。
当前可以申请参数化小实例的独立执行前验收；没有真实汽车实施/经济节省/跨企业泛化结论，企业预算与公共预算不等价。
''')
    gate=dict(identity='B1R-STRUCTURAL-20261206-V1',T1_STRICT_FLEXIBILITY_CONDITION='PROVED_S02',T1_COMMITMENT_THRESHOLD='PROVED_S03_S04_RESTRICTED_CLASS',T1_ZERO_VALUE_CONDITION='PROVED_COMMON_BOTTLENECK',T2_NONTRIVIAL_BOUND_STATUS='NO_NEW_NONCLASSICAL_BOUND',T3_STRICT_RANK_REVERSAL_CONDITION='PROVED_CONDITIONAL_S05',T3_MASKING_CONDITION='PROVED',T3_BOTTLENECK_TRUNCATION_CONDITION='PROVED',OPTIMAL_POLICY_SWITCH_STATUS='PROVED_POSITION_SET_SWITCH_ONLY; STRICT_OPTIMAL_RISK_IDENTITY_SWITCH_NOT_PROVED',T1_T3_INTEGRATED_MECHANISM_STATUS='CONDITIONAL_STRUCTURAL_CONNECTION',GENERALIZATION_SCOPE='symmetric two-product; G-only integer-r star; general network UNKNOWN',PROVED_THEOREM_COUNT=5,COUNTEREXAMPLE_COUNT=len(counters),NONTRIVIAL_STRUCTURAL_RESULT_STATUS='CONDITIONAL; novelty unknown',PARAMETERIZED_CASE_COMPLETE=True,PARAMETERIZED_CASE_TRACEABILITY='ALL_CONFIG_LEAVES_DESIGN_OR_DERIVED_NO_EMPIRICAL_CLAIM',PARAMETERIZED_CASE_PHYSICAL_VALIDITY='BASE_PROJECTION_AND_EVENT_WITNESSES_PASS; GENERALIZED_STATIC_ONLY',PARAMETERIZED_CASE_READINESS='CONDITIONAL',AUTOMOTIVE_PARAMETER_STATUS='BLOCK',AUTOMOTIVE_UNRESOLVED_CRITICAL_PARAMETERS=['releases','plan interpretation','PRE quotas','shared volume/storage','costs/budget','future supply','resource risk/recovery'],P0_TARGETED_RESOLUTION_STATUS='MECHANISM_DESIGN_ONLY_REAL_CASE_37_BLOCKS_NOT_RELABELED',PARAMETER_PROVENANCE_COVERAGE=dict(mechanism_registered_leaves=len(evid),registered_fraction=1.0,definition='configuration leaves, not independent empirical quantities',real_calibration=None),PARAMETER_SENSITIVITY_STATUS='COMPLETE_1728_GRID_PLUS_SEPARATE_RANK_BOUNDARY',NEW_FULLTEXT_REVIEW_COUNT=0,CLOSEST_COMPETITOR_COMPARISON_STATUS='PARTIAL_TWO_EXISTING_ORIGINALS_REREAD',T1_NOVELTY_STATUS='NOVELTY_UNKNOWN',T2_NOVELTY_STATUS='KNOWN_RESULT',T3_NOVELTY_STATUS='NOVELTY_UNKNOWN',INTEGRATED_THEORY_NOVELTY_STATUS='NOVELTY_UNKNOWN',UNRESOLVED_LITERATURE_GAPS=['DECROIX13','MA02','SAWIK21','FORD15/22','CIE24','EJOR26'],RETAINED_CONTRIBUTIONS=['formed BTO scoped model','conditional flexibility/formation threshold','restricted risk/position mechanism'],DOWNGRADED_CONTRIBUTIONS=['T2 generic bounds','risk flip as stand-alone novelty'],REJECTED_CONTRIBUTIONS=['implemented endogenous normal-PRE scheduling','new general regret method'],RECOMMENDED_RESEARCH_ROUTE='B_CONDITIONAL_A_FALLBACK',REGRET_AUXILIARY_STATUS='OPTIONAL_NOT_MAIN_OBJECTIVE',MINIMAL_PILOT_READINESS='CONDITIONAL_PENDING_CONFIG_AND_ADAPTER_FREEZE',HISTORICAL_FILES_UNCHANGED=True,FROZEN_BTO_CORE_UNCHANGED=True,NEW_GUROBI_INITIALIZATIONS=0,NEW_OPTIMIZE_CALLS=0,ML_FITS=0,EXECUTION_AUTHORIZED=False,THEORY_RESEARCH='CONDITIONAL_GO',PARAMETERIZED_CASE='CONDITIONAL',REAL_AUTOMOTIVE_CASE='BLOCK')
    js('research_readiness_gate.json',gate)
    md('structural_theory_research_report.md',f'''# 第三阶段实际研究结果
已交付5组带条件证明，8类反例；不是新增普遍原创定理。1,728上下文、51端点物理政策、{summary['policy_context_checks']}条全可行政策上下文、4,500目标阈值检查、153项不同程序暴力交付核验通过。严格固定物理灵活性见432个上下文；重新优化服务严格增益仅24个，零服务增益1704个，均保留。数量为设计网格记录，不是独立企业实验样本。
关键新增推导是k_min=max(0,v−H,2(v−d)+)、Cmin=v+p*kmin；新运输/配套条件将旧T3严格排序截断；同预算B4下F1与F2的全部SC最优前置量分别1与0，服务均2，费用4与3。固定风险翻转并不等于最优政策切换：偏置总成见证同成本被balanced方案改进。未建立更强“严格最优风险身份切换”定理，不作正面包装。
两个可读取、完整数值且实际通过冻结schema的独立机制实例（双产品、三产品非单位BOM）已经构造；双产品端点形成与Q投影有证明和逐策略PRE轨迹，三产品尚未做独立完整数值认证。参数来源逐leaf登记，费用为透明归一化设计，无伪造企业金额。汽车案例使用原公开结构加独立设计patch，其余关键项NULL/BLOCK。
原BOMA类共享={bom['A_shared']}、B类底层通用料→不同非VIN总成={bom['B_shared']}；B类机制不冒充原企业关系。原T3无匹配NR，故只保留原精确Q；新子类的匹配NR单独计算且只在可行域收缩条件下解释非负损失。
新获取全文0；既有COMMON04和POM21参数/命题目标段实际重读，缺失主文仍UNKNOWN。一般共享价值、下游保护、物料界、后悔均非新方法。最有潜力为有限形成/剩余加工/齐套下的条件性阈值与位置机制；仍需最强竞争全文核验。
路线B条件性保留，T2支撑、后悔辅助。可以申请下一轮小型候选独立验收，但12调用配置/接口/身份冻结尚需完成，不能直接执行。理论CONDITIONAL_GO，参数化CONDITIONAL，真实汽车BLOCK。历史保护与13文件核心通过，新增Gurobi初始化/optimize/ML均0；旧授权未修改。
''')
    titles=[p.name for p in OUT.glob('*') if p.is_file() and p.suffix in ['.md','.csv','.json'] and p.name not in ['sha256_manifest.csv','delivery_index.md']]
    md('delivery_index.md','# 第三阶段交付索引\n\n独立身份B1R-STRUCTURAL-20261206-V1。结论见research_readiness_gate.json及structural_theory_research_report.md。\n\n'+'\n'.join('- '+n for n in sorted(titles))+'\n\n脚本：research.py（完整枚举、两个实例生成）；provenance.py（历史保护、PR身份、原BOM及汽车候选）；deliver.py（参数登记与报告）。所有输出仅本目录，原冻结核心不改。evidence/保留全政策、形成轨迹、阈值核验及原BOM共享证据。原件全文不公开；按既有授权使用独立Draft PR留档，不合并、不启动求解。validate.py记录正负向静态检查。\n')
    table('sha256_manifest.csv',[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='sha256_manifest.csv'])
    print(json.dumps(dict(reports=len(titles)+2,registered_parameter_leaves=len(evid),static_matrix=stats,gate=gate['THEORY_RESEARCH']),ensure_ascii=False))
if __name__=='__main__':main()

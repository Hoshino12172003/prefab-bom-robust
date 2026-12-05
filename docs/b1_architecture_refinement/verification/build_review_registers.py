"""Build current-draft registers; refuse changes after SHA signing. No solver."""
import csv
import json
import re
from pathlib import Path

OUT=Path(__file__).resolve().parents[1]
ROOT=OUT.parents[1]
OLD=ROOT/'docs/b1_automotive_network_architecture'


def table(name,rows):
    p=OUT/name
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def equations(path,prefix):
    text=path.read_text(encoding='utf-8');result={}
    for m in re.finditer(r'\$\$(.*?)\$\$',text,re.S):
        tag=re.search(r'\\tag\{('+re.escape(prefix)+r'\.\d+)\}',m.group(1))
        if tag:result[tag.group(1)]=(m.group(1),text.count('\n',0,m.start())+1)
    return result


def main():
    assert not (OUT/'sha256_manifest.csv').exists(),'Signed delivery must not be overwritten'
    before=equations(OLD/'07_B1_complete_mathematical_model.md','B1')
    after=equations(OUT/'02_refined_complete_model.md','B1R')
    topics=[
      ('活动完成与零日拓扑','提前期从下界改为固定完成映射，并严格规定零日消耗先于产出','固定lead；零日依赖DAG'),
      ('合法准备/追索索引','全部保护作业在tau前完成；保留风险后必要期末管道；跨日资源期不重复','tau位于两个资源期之间；资源尾部有定义'),
      ('保护期初','保留零保护期初，明确物理状态和固定批次资格','正常库存单独在tau给定'),
      ('准备物料平衡','固定类投入产出替代可任意重贴标签的物理总量','预先给定合法类转换，无免费免疫转换'),
      ('终端保护资格','显式加入非保护资格状态终端X=0，而非只靠文字索引','中间状态可用但终端归零'),
      ('逐日准备资源','对全部同日子事件和跨日占用核统一求和','核支持外为0；日资源不得逐子事件复制'),
      ('窗口准备配额','保留总量配额，区分逐日能力与专用准备资源','不是企业真实剩余能力'),
      ('准备仓储','按同物理位置跨类聚合；专用/净准备库容明确','正常准备轨迹缺失时不能宣称不挤占'),
      ('库存暴露','排除最后事件以免e+1未定义；零日子事件delta=0','无最低持有时间'),
      ('管道状态','显式记录在制/在途，保护管道tau为0，风险后期末管道不可履约','历史在途不混入新启动'),
      ('准备费用','补齐活动-事件求和并分取得/加工/运输/节点与管道费用','不适用结构零与未知数值区别'),
      ('准备预算','保持同口径预算与二级费用','透明归一化不等于企业货币预算'),
      ('锁定归属','固定zeta与批次类，X_L=zeta X、X_F=(1-zeta)X','不同释放属性必须分批次；资格为数据'),
      ('累计释放','各事件非递减K与余量L，禁止用即时容量曲线重锁','floor精确；释放与原物料总量守恒'),
      ('tau共同库容','显式N+X物理总量，含自由与锁定，物料和共同上界','正常合格边界固定；数值库容待冻结'),
      ('追索物料平衡','可用F与锁定L分开；唯一历史到货和释放只计一次','完整BOM在活动消耗，交付只扣整车'),
      ('逐事件非负','把时间余额定义到每个子事件而非仅日净值','不允许先消耗后以同日产出补平'),
      ('逐日风险后资源','统一全部同日子事件及资源尾部占用','资源单位及消耗日按接口明确'),
      ('运营资格','只允许预先有物理依据的资格/掩码，配方单位不随风险任意变','不以同物料组推断替代'),
      ('揭示及追索物理库容','覆盖e=0及所有到货峰值，自由+锁定共同计占','日内峰值/交叉装卸口径需声明'),
      ('需求和交付释放','保持整数完整车辆、需求上限和release','聚合类部分交付不是分数车辆'),
      ('BTO装配资格','建立order-tagged最终活动、成车状态与唯一兼容交付连接','BTO与MTS独立；无早产后换标签'),
      ('按期服务','保持完整车辆按各订单release/due计量','w默认1；不把中间件计交付'),
      ('积压记录','仅对已释放订单定义未完成量','不叠加为主目标重复惩罚'),
      ('迟交和未交','分别记录期后交付和期末未交','需求上限保证非负'),
      ('正常计划模式','FIXED等式与UPPER上界独立，所有同日活动统一计量','实际planned_flow含义仍UNKNOWN'),
      ('历史批次到货','唯一批次、明确延迟接口及H外余额，不重复tau前已完成流','纯发运启动中断不自动影响历史在途'),
      ('非预见性与充分状态','第一阶段仅一份，使用批次xi而非物理SKU总量','全轨迹揭示；无跨界作业/资源或额外状态'),
      ('不完全追索值','Y为空时为负无穷，不能记0服务','未知/超时不是不可行认证'),
      ('鲁棒可行域','显式P_R对所有场景存在追索；空域报告不可行','有界输入和有限整数变量保证可达性'),
      ('Direct有限场景','每场景完整硬追索块，服务eta约束','没有虚拟松弛来掩盖不可行'),
      ('二级费用','固定认证V星且全部场景可行后最小同口径费用','无epsilon或只用子集成本认证'),
      ('完整最优政策集','保留轨迹费用与批次状态，而非只定义物理库存','费用不一定由终端数量确定'),
      ('位置范围','在完整二级最优集合中跨批次汇总物理位置范围','上下界不能任意同时拼接'),
      ('风险组合','风险事件nu与物料事件e分开；可选预算单位明确','保留共同源；不重定义B0 Gamma'),
      ('风险完整参数映射','分供给、加工、发运、历史延迟、锁定及资格接口','同源同z；未启用保持名义'),
      ('等价与安全压缩','比较所有可行xi的完整追索及硬可行性','单政策相等Q/RHS不足以压缩'),
      ('BOM时空资源界','用可验证势及唯一外部来源定义右端，计嵌入总成、释放、历史与可达性','单产出固定BOM可专门化；联产/替代需另证'),
      ('精确聚合','BTO活动和成车身份同步聚合，批次属性进入签名','不是按group或相同BOM单独合并')]
    assert len(topics)==39
    rows=[];index=[]
    for i,(title,reason,assumptions) in enumerate(topics,1):
        old=f'B1.{i:02d}';new=f'B1R.{i:02d}'
        old_tex,old_line=before[old];new_tex,new_line=after[new]
        rows.append(dict(old_formula=old,new_formula=new,module=title,
          before_expression=old_tex,after_expression=new_tex,mathematical_reason=reason,
          applicable_conditions=assumptions,review_status='REVIEWED_EXPLICIT_SPECIFICATION',
          closure_scope='MATHEMATICAL_NOT_EMPIRICAL_OR_SOLVER_ACCEPTANCE',
          original_source='docs/b1_automotive_network_architecture/07_B1_complete_mathematical_model.md',
          original_line=old_line,refined_source='02_refined_complete_model.md',refined_line=new_line))
        index.append(dict(formula=new,old_formula=old,title=title,file='02_refined_complete_model.md',line=new_line))
    table('formula_revision_audit.csv',rows);table('formula_index.csv',index)

    symbols=[
      ('N,M','物理节点、物料','有限集合','原网络、products'),
      ('S,n(s),m(s),C_phys','资格状态及物理节点/SKU映射、同物理组集合','有限集合/映射','BTO可带订单标签；物理上界跨标签共享'),
      ('G,L,l=(s,g)','保护批次属性及合法状态-批次对','有限集合','事前资格/归属数据'),
      ('L_B','允许终端保护的状态-批次集合','L的子集','未许可X=0'),
      ('zeta_l','保护批次锁定资格','0或1，固定参数','不允许优化器任意拆分'),
      ('A-,A+','准备/追索合格活动a','有限集合','完整BOM生产、运输、采购；最终活动可带订单标记'),
      ('b-_{la},b+_{la}','准备活动投入/产出','物料单位/批，非负整数','固定类转换；无免费重标签'),
      ('b-_{sa},b+_{sa}','追索活动投入/产出','物料单位/批，非负整数','自由库存资格完整'),
      ('ell_a','固定到合格产出提前期','非负整数日','零lead使用子事件DAG'),
      ('D-,D+,W,H,t,d','准备/追索日集合、准备窗口、追索期末及日索引','整数日','tau位于两个资源期之间，post从1开始'),
      ('E-,E+,E_t,e,j','阶段事件、同日子事件及启动事件索引','有限有序集合','e为物料流事件，不是风险事件nu'),
      ('theta_e,kappa(a,e),rank','事件时钟、完成事件及拓扑次序','日、事件索引','完成不早于开始；固定lead取等号'),
      ('Q-,Q+','合法活动-启动事件对','有限索引集合','pre全部完成；post可有期末管道'),
      ('h,k^{-/+}_{ha,j}','资源及时间占用核','资源单位/批','支持外为0，所有同日事件统一求和'),
      ('C-_{ht},C+_{ht}(omega),O^N_{ht}(omega)','准备/追索逐日毛能力、已启动正常任务固定占用','资源单位/日','新作业可用C+减O；输入若已净扣不得再扣'),
      ('bar k-_{ha},bar C-_h','总配额用量系数及资源总量','资源单位/批；资源单位','与逐日能力独立声明'),
      ('U^-_{se},V^-_{ne}','准备物料上界、共同净/专用库容','物料单位；体积等统一库容单位','缺失数值不补0或无穷'),
      ('U_{c0},V_{n0},U_{ce},V_{ne}','tau及追索物理SKU组/共同库容','同上','可用与锁定、不同订单标签总量共同计入'),
      ('v_s','物料共享库容换算','库容单位/物料单位','source运输size=0不能替代'),
      ('q^-_{ae},J_{le},X_l','准备活动量、节点批次库存、终端库存','非负整数；批/物料单位','第一阶段一份'),
      ('X_l^L,X_l^F','固定锁定/自由归属数量','物料单位，派生整数','由zeta和X决定'),
      ('H_l,Z^-_{ae},P^{-/+}_{a,e}','节点暴露、管道暴露、未完成批次','物料单位日；批日；批','P+还带omega索引；无双重节点计量'),
      ('c^u_a,c^p_a,c^f_a','取得、加工增量、运输单位费用','货币或标准化费用/批','未知与不适用结构零分开'),
      ('h_l,g_a','节点持有率、管道机会费用率','费用/(物料单位日)；费用/(批日)','成本本金不得再付一次'),
      ('C_prep,B','同口径准备费用及预算','货币/标准化费用','不自动等于企业预算'),
      ('rho_{lt}(omega),K_{lt},R_{le},L_{le}','累计合格比例、已释放、增量释放、未释放','比例；物料单位','后三者还带omega/X依赖'),
      ('N_s,H^N_{se}(omega)','tau已合格正常库存、历史到达','物料单位','正常账与准备账不重复'),
      ('q+_{ae omega},F_{se omega}','风险后活动与可用库存','非负整数，批/物料单位','管道与锁定不在F中'),
      ('O,o,D_o,r_o,d_o,w_o','订单类、数量、release、due、服务权重','有限集合；辆；日；无量纲','默认w=1'),
      ('C（calligraphic）,a^o,s_o,u_{aoe omega}','最终配方-订单兼容、带类活动/成车状态/批次','合格集合；活动；状态；非负整数','BTO开工release约束；每批一辆'),
      ('chi_{so},y_{oe omega}','成车提取系数与交付','物料单位/辆；整数辆','不再扣第二次组件BOM'),
      ('S_omega,B_{ot omega},Late,Unmet','按期服务、积压、迟交、期末未交','辆或加权辆；整数辆','B_ot非经济预算B'),
      ('mu_{ja},bar f_{jt},PLAN','计划行计量、给定流量和固定/上界模式','流量单位/批；流量单位；枚举','j在此为计划行索引，局部作用域'),
      ('ell（script）,v_ell,t^0_ell,s_ell','唯一历史批次、数量、发运日、到达状态','ID；物料单位；日；状态','不与提前期ell_a混淆'),
      ('Delta_ell,t_tilde_ell','历史批次延迟和实际到达日','非负整数日；日','只选tau时在途批次'),
      ('p,P-,P_R,xi','完整准备轨迹、其可行域、鲁棒可行域、批次终端向量','轨迹；集合；集合；整数向量','xi不含丢失的管道/未来资源；必要时须增广'),
      ('Y(xi,omega),Q(xi,omega)','完整追索可行域及最大服务','集合；服务量或负无穷','空域不是0服务'),
      ('eta,V*,C*,P*,X_lower,X_upper','服务变量、一级值、二级费用、最优轨迹集、物理库存范围','服务；服务；费用；集合；物料单位','先认证一级，再二级，无epsilon'),
      ('phi(xi)','形成xi的最低准备费用','费用或正无穷','终端代替轨迹需保留该函数'),
      ('nu,R,R_k,k(nu),z_nu','风险事件、选项集、源事件子集、源、激活变量','有限集合；0/1','nu区别于物料事件e'),
      ('M_{hk},iota^I_nu','共同源-资源关联、接口开关','[0,1]；固定0/1','I=S/P/D/H/L；原数值矩阵尚未冻结'),
      ('a_nu,d_nu,s_nu,u_nu,delta_nu(t)','风险onset、duration、severity、recovery、损害','日；日；[0,1]','全部为事前输入，不从Q反选'),
      ('A z<=b,varpi,Gamma,Z','事件相容行、权重、可选组合预算、事件集','相容约束；声明单位','不是概率，不修改B0 Gamma'),
      ('lambda^I_{ht},C^S,C^P,C^D','各接口可用比例与供给/生产/发运能力','[0,1]；资源单位/日','同源同z；max损害规则'),
      ('L^H_{ell nu},D^H_{ell nu},T^N_ell,vartheta_{h ell},O^{N,other}','历史lag幅度/lag/名义暴露、持续资源系数、其它固定占用','日；日；日集合；资源/物料单位；资源单位','仅声明持续占用时适用；吞吐型历史启动不重扣'),
      ('L^L_{lj nu},D^L_{lj nu},r_{lj}(z),psi_l(t,z),rho_l^0','合格lag幅度、合格lag、单调完成日、已到释放索引、名义累计','日；日；日；索引；比例','固定M与事件损害决定lag；先后约束防已释放重锁'),
      ('Phi,Omega_F,sim','完整物理参数映射、有效目录、全域等价','函数；有限集合；等价关系','包含硬可行性与库存依赖floor'),
      ('pi_v,gamma_{oe},A_pi','时间物料势、交付势权及外部源上界','一致资源势单位','普通LP守恒证书'),
      ('r_{mp},R(v),lambda_{ht}','叶物料嵌入量、时空可达标记、资源乘子','叶单位/物料单位；0/1；势/资源单位','联产/替代必须另证势合法')]
    table('symbol_register.csv',[dict(scope='B1R_AND_UR',symbol=s,meaning=m,domain_units=u,conditions=c) for s,m,u,c in symbols])
    content=['# 完整符号和公式索引','',
      '主模型符号登记见symbol_register.csv，模型39组公式见formula_index.csv，逐组原/新表达见formula_revision_audit.csv。',
      '风险事件统一用nu（数学写作$\\nu$），物料流子事件用$e$；同名局部理论符号仅在各自小节内使用。',
      'T1中$K$为预加工配额、$H$为风险后加工量；它们不同于主模型的累计释放$K_{lt}$与规划期末$H$。T3中$g$为第三配套上限，不同于主模型管道费率$g_a$。T2中的节点$v$也不同于T1目标服务$v$。','',
      '| 修订编号 | 原编号 | 模块 | 源文件行 |','|---|---|---|---|']
    content += [f"| {r['formula']} | {r['old_formula']} | {r['title']} | {r['line']} |" for r in index]
    content += ['','完整性条件：有限合法索引、非负整数物料/批次、事前固定批次资格、零日DAG、资源支持日定义完整、同口径费用与预算。数据未知不自动置零。',
      '理论子文档各自给出T1.01–14、T2.01–08、T3.01–03和UR.01–09。完整跨文件编号另存all_formula_index.csv。','']
    (OUT/'03_symbols_and_formula_index.md').write_text('\n'.join(content),encoding='utf-8')
    all_index=[]
    for name,prefix in [('02_refined_complete_model.md','B1R'),('04_T1_inventory_resource_thresholds.md','T1'),('05_T2_BOM_spatiotemporal_bounds.md','T2'),('06_T3_risk_criticality_migration.md','T3'),('07_complete_uncertainty_interface.md','UR')]:
        for key,(formula,line) in equations(OUT/name,prefix).items():
            all_index.append(dict(formula=key,file=name,line=line,expression=formula))
    table('all_formula_index.csv',all_index)

    claims=[
      ('STATE-SUFF','PROVED','NOVELTY_UNKNOWN','完整批次终端xi在无跨界作业/资源及其它路径记忆下确定Y与Q','02_refined_complete_model.md','I节'),
      ('STATE-AGG-FAIL','COUNTEREXAMPLE','NOVELTY_UNKNOWN','同物理总量但不同自由/锁定批次不决定同一Q','verification/verify_refinement.py','test_terminal_physical_total_not_sufficient'),
      ('STATE-COST-FAIL','COUNTEREXAMPLE','KNOWN_RESULT','相同终端库存不同暴露费用；需轨迹或phi','02_refined_complete_model.md','I节'),
      ('T1-P1','PROVED','NOVELTY_UNKNOWN','基础目标可行性和最低费用充要关系','04_T1_inventory_resource_thresholds.md','T1.02–04'),
      ('T1-P2','PROVED','NOVELTY_UNKNOWN','分段费用、预算与形成配额整数逆','04_T1_inventory_resource_thresholds.md','T1.05–07'),
      ('T1-P3','PROVED','NOVELTY_UNKNOWN','一般非负线性资源下精确整数区间及费用端点','04_T1_inventory_resource_thresholds.md','T1.08–11'),
      ('T1-EMBED','CONDITIONAL','NOVELTY_UNKNOWN','子类资源描述须是完整形成域而不只是必要界','04_T1_inventory_resource_thresholds.md','T1-P3'),
      ('T1-P4','PROVED','NOVELTY_UNKNOWN','联合形态可实施性/费用增益及平坦最优区间','04_T1_inventory_resource_thresholds.md','T1-P4'),
      ('T1-P5','PROVED','NOVELTY_UNKNOWN','互斥单产品风险星型推广的离散凸目标','04_T1_inventory_resource_thresholds.md','T1.12–14'),
      ('T1-GENERAL-FAIL','COUNTEREXAMPLE','NOVELTY_UNKNOWN','缺原料、非单位转换、同风险重复分配均破坏基础简式','04_T1_inventory_resource_thresholds.md','反例1–6'),
      ('T2-P1','KNOWN_RESULT','KNOWN_RESULT','守恒势与资源乘子的LP有效证书','05_T2_BOM_spatiotemporal_bounds.md','T2.01–03'),
      ('T2-P2','PROVED','NOVELTY_UNKNOWN','固定单产出BOM嵌入物料与前向时间可达势专门化','05_T2_BOM_spatiotemporal_bounds.md','T2.04'),
      ('T2-ACCOUNT-FAIL','COUNTEREXAMPLE','KNOWN_RESULT','自由叶不足界漏总成，历史/释放可能被重复计算','05_T2_BOM_spatiotemporal_bounds.md','B1.38整改反例'),
      ('T2-P3','KNOWN_RESULT','KNOWN_RESULT','gcd与多组件联合整数取整严格加强LP','05_T2_BOM_spatiotemporal_bounds.md','T2.05–07'),
      ('T2-P4','KNOWN_RESULT','KNOWN_RESULT','二元cover有效但不能直接套一般整数类交付','05_T2_BOM_spatiotemporal_bounds.md','T2-P4'),
      ('T2-P5','KNOWN_RESULT','KNOWN_RESULT','单商品单位活动事件网络的最大流割精确投影','05_T2_BOM_spatiotemporal_bounds.md','T2.08'),
      ('T2-GENERAL-PROJECTION','CONDITIONAL','NOVELTY_UNKNOWN','一般多投入整数BOM无已证明紧凑精确投影','05_T2_BOM_spatiotemporal_bounds.md','T2-P5边界'),
      ('T3-Q','PROVED','NOVELTY_UNKNOWN','特定两工序共同组件网络精确服务表达','06_T3_risk_criticality_migration.md','T3.01'),
      ('T3-P1','PROVED','NOVELTY_UNKNOWN','库存位置、剩余需求与风险后工序的严格排序条件','06_T3_risk_criticality_migration.md','T3.02'),
      ('T3-P2','PROVED','NOVELTY_UNKNOWN','共同组件饱和可遮蔽并可解除遮蔽','06_T3_risk_criticality_migration.md','T3-P2'),
      ('T3-P3','PROVED','NOVELTY_UNKNOWN','第三共同配套截断保留严格排序的充要条件','06_T3_risk_criticality_migration.md','T3.03'),
      ('T3-P4','COUNTEREXAMPLE','NOVELTY_UNKNOWN','静态单风险加同口径二级费用唯一选错政策','06_T3_risk_criticality_migration.md','T3-P4'),
      ('MPC-DIRECT-FAIL','COUNTEREXAMPLE','KNOWN_RESULT','一般库存RHS不满足凸包与参数半空间直接交换','08_literature_proposition_comparison.md','MPC节'),
      ('UR-EQUIV','KNOWN_RESULT','KNOWN_RESULT','完整有限事件像集合全域去重与隐式集合精确等价','07_complete_uncertainty_interface.md','UR.09'),
      ('UR-MONOTONE','PROVED','NOVELTY_UNKNOWN','顺序释放时钟生成非递减累计合格量，无重新锁定','07_complete_uncertainty_interface.md','UR.07–08'),
      ('REC-RELATIVE','CONDITIONAL','KNOWN_RESULT','无强制作业且全部外部库存可容纳时零运营证明相对完全追索','01_independent_mathematical_review.md','不完全追索节')]
    table('theory_claim_register.csv',[dict(claim_id=i,mathematical_status=s,novelty_status=n,claim=c,file=f,proof_locator=p) for i,s,n,c,f,p in claims])

    source_status=[
      ('POM21','10.1111/poms.13286','ACCEPTED_MANUSCRIPT_PDF_ACQUIRED','JOURNAL_VOR_NOT_ACQUIRED_VERSION_DIFFERENCES_UNKNOWN','sources/POM21_author.pdf','section3;section4;section6;appendixA7_A8;PDF40_41_visual','https://openaccess.city.ac.uk/id/eprint/25072/1/Mitigating_product_shortages_vf_with_authors.pdf'),
      ('FORD22','10.1080/00207543.2021.1975058','MAIN_PDF_NOT_ACQUIRED_403','MAIN_FORMULAS_AND_PROPOSITIONS_UNKNOWN','../b1_automotive_network_architecture/sources/FORD22_SUPPLEMENT.pdf','existing_main_excerpts_and_official_full_supplement_only','https://doi.org/10.1080/00207543.2021.1975058'),
      ('CIE24','10.1016/j.cie.2024.110170','MAIN_PDF_NOT_ACQUIRED_403;SSRN_PRECURSOR_403','FULL_MODEL_PROPOSITIONS_UNKNOWN','','publisher_preview_SSRN_abstract_only','https://doi.org/10.1016/j.cie.2024.110170'),
      ('EJOR26','10.1016/j.ejor.2025.09.008','MAIN_PDF_NOT_ACQUIRED_403','INTEGER_DOMAINS_CUTS_AND_PROPOSITIONS_UNKNOWN','','publisher_preview_only','https://doi.org/10.1016/j.ejor.2025.09.008'),
      ('MPC26','10.1007/s12532-025-00300-3','PUBLISHER_PDF_ACQUIRED','NOT_ALL_ALGORITHM_EXPERIMENT_DETAILS_REVIEWED','sources/MPC26.pdf','assumptions1_6;section3;theorem1_proof;pricing;PDF5_10_visual','https://doi.org/10.1007/s12532-025-00300-3')]
    table('core_fulltext_status.csv',[dict(source_id=i,DOI=d,acquisition=a,remaining_limit=l,local_file=f,actually_reviewed=r,source_url=u) for i,d,a,l,f,r,u in source_status])
    comparisons=[]
    for sid,doi,access,limit,path,reviewed,url in source_status:
        for task in ('T1','T2','T3'):
            if sid=='POM21':
                content={'T1':'theorems3_4 and appendixA7_A8: echelon inventory-own reserve substitution;upstream inventory-downstream reserve complementarity',
                  'T2':'serial single-product assumptions A1_A8;not a certificate of no prior multi-product cut results',
                  'T3':'downstream transformed stock protection;serial structure and known duration;no claim of generic shared-component theorem'}[task]
                difference={'T1':'our target-integer-service/formation-quota/budget interval differs from renewal expected-cost/rate decisions;novelty UNKNOWN',
                  'T2':'our odd-cycle rounding is classical MIP,not attributable as new because serial paper differs',
                  'T3':'our residual-conversion/common-input/third-component conditions have different hypotheses;other prior coverage UNKNOWN'}[task]
                loc='accepted manuscript section3 A1_A8;section6 theorem3_4;appendixA7_A8'
            elif sid=='MPC26':
                content='assumptions1_6;theorem1;models8_10;interdiction-type binary first-stage links;convex-hull master;CG pricing'
                difference={'T1':'not a source of the same resource threshold theorem;no exclusion of related results elsewhere',
                  'T2':'integer strengthened CCG already covered;our inventory RHS fails direct face-intersection step;reformulation possibility UNKNOWN',
                  'T3':'not verified to prove these risk-switch conditions;absence of a matching theorem not established'}[task]
                loc='publisher PDF section2;section4.1 theorem1/proof;section4.2'
            else:
                content={'FORD22':'public mitigation/sourcing/inventory/response-time scope;full main proposition UNKNOWN',
                  'CIE24':'preview: shared BOM network and inventory positioning;full equations/propositions UNKNOWN',
                  'EJOR26':'preview: BOM multi-cycle uncertain supply/production/transport;partial Benders;full domains/cuts UNKNOWN'}[sid]
                difference='UNKNOWN_AT_PROPOSITION_LEVEL;do not infer novelty or absence from inaccessible fulltext'
                loc='publisher preview;existing source access ledger'
            comparisons.append(dict(source_id=sid,theory_task=task,DOI=doi,URL=url,acquisition=access,
                source_fact=content,formula_proposition_locator=loc,B1_comparison=difference,
                mathematical_equivalence_not_proved=True,novelty_result='NOVELTY_UNKNOWN',remaining_limit=limit))
    table('literature_proposition_comparison.csv',comparisons)
    print(json.dumps(dict(formula_rows=len(rows),all_numbered_formulas=len(all_index),symbols=len(symbols),claims=len(claims),core_literature=5,proposition_comparisons=len(comparisons)),ensure_ascii=False))


if __name__=='__main__':main()

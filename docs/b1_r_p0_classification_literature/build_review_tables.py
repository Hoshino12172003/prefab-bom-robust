"""Serialize manually reviewed evidence; no literature content inferred from abstracts."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from recompute import OUT,write_csv,dump

papers=[
 ('MA02','Ma; Wang; Liu (2002)','Commonality and postponement in multistage assembly systems','10.1016/S0377-2217(01)00314-9','https://www.researchgate.net/publication/223343743_Commonality_and_postponement_in_multistage_assembly_systems'),
 ('DECROIX13','DeCroix (2013)','Inventory Management for an Assembly System Subject to Supply Disruptions','10.1287/mnsc.1120.1660','https://pubsonline.informs.org/doi/abs/10.1287/mnsc.1120.1660'),
 ('SAWIK21','Sawik (2021)','On the risk-averse selection of resilient multi-tier supply portfolio','10.1016/j.omega.2020.102267','https://badap.agh.edu.pl/publikacja/132845'),
 ('FORD15','Simchi-Levi et al. (2015)','Identifying Risks and Mitigating Disruptions in the Automotive Supply Chain','10.1287/inte.2015.0804','https://www.researchgate.net/publication/283274831_Identifying_Risks_and_Mitigating_Disruptions_in_the_Automotive_Supply_Chain'),
 ('SANCI22','Sanci et al. (2022)','Mitigation strategies against supply disruption risk: a case study at the Ford Motor Company','10.1080/00207543.2021.1975058','https://www.tandfonline.com/doi/full/10.1080/00207543.2021.1975058'),
 ('DUC24','Nguyen Trong Tri Duc; Buddhakulsomsiri; Pham Duc Tai (2024)','A mathematical model for the integrated problem of production network design and inventory positioning','10.1016/j.cie.2024.110170','https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4516180'),
 ('JAOUI26','Jaoui et al. (2026)','Multi-cycle production network design under supply uncertainty','10.1016/j.ejor.2025.09.008','https://www.sciencedirect.com/science/article/pii/S0377221725007258'),
]
fields=['research_question','mathematical_model','decision_variables','inventory_forms','BOM_structure',
        'risk_type','production_transport_constraints','core_theorems','parameter_construction','experimental_design','mathematical_difference']
review=[]
for pid,authors,title,doi,url in papers:
    z=dict(source_id=pid,authors=authors,title=title,doi=doi,access_date='2026-12-06',url=url,
           fulltext_status='BLOCK',version='FULL_MAIN_TEXT_NOT_ACQUIRED',locator='UNKNOWN_FULLTEXT',
           **{k:'BLOCK: UNKNOWN; no inference from abstract or snippets' for k in fields})
    if pid=='MA02':
        z.update(fulltext_status='FULLTEXT_REVIEWED',version='Author-uploaded published article text; Liming Liu 2019-01-08; PDF not downloaded',
          locator='pp525-527 Section2 Eq(1)-(5); pp528-530 Propositions1-3; pp530-533 Proposition4 Eq(28), Eq(40); pp534-536 Section6 Fig3',
          research_question='共同组件与延迟差异化在多阶段装配中的成本判据。',
          mathematical_model='期望成本最小化，产品服务约束；Eq(5)。',
          decision_variables='共同化阶段k及各节点基库存S；延迟模型选择LCO。',
          inventory_forms='组件、共用件、半成品/WIP及成品库存。',
          BOM_structure='n阶段、m产品；各阶段装配一个组件；Fig1。',
          risk_type='独立周期正态需求；非供应中断风险集。',
          production_transport_constraints='生产能力无限；固定加工/采购提前期；无本模型的F/J离散容量切断。',
          core_theorems='Propositions1-3给基库存；Proposition4/Eq(28)给共同化判据；Eq(40)给LCO边际成本。',
          parameter_construction='Section6设相同费用/服务参数及T_k=T、L_k=L+k*l，分析成本曲率。',
          experimental_design='解析特例、Fig3示意及LCO搜索；未提供本25组有限容量实验。',
          mathematical_difference='S-T1.2是有限S/K/H下的整数最坏服务费用阈值；该文是无限产能的需求基库存/提前期成本模型。差异不能证明全球原创。')
    if pid=='FORD15':
        z.update(fulltext_status='FULLTEXT_REVIEWED',version='Author-uploaded published article text; Yehua Wei 2015-12-09; PDF not downloaded',
          locator='p378 TTR/TTS; pp379-383 Figs1-6; pp386-388 AppendixA TablesA.1/A.2 and unnumbered ST/MT LPs; p388 Algorithm1; p388 AppendixB TTS LP',
          research_question='按中断后最优响应损失识别供应网络风险暴露。',
          mathematical_model='TTR最小化加权缺货LP；TTS最大化无损存续时间LP。',
          decision_variables='产出u、材料流y、损失l；TTS模型增加时间t。',
          inventory_forms='节点既有库存s及在途库存为输入，非前期库存形成决策。',
          BOM_structure='MT以零件类型r_kj及替代来源集P_jk约束齐套。',
          risk_type='节点/边中断及TTR不确定性，不需先估中断概率。',
          production_transport_constraints='工厂产能与BOM流守恒；忽略显著加工提前期及改道/换线费用；无本独立F运输配额。',
          core_theorems='AppendixA Algorithm1依次优化TTR目标得Pareto配置；未提出本k_min闭式。',
          parameter_construction='Ford运营数据和专家TTR；数据脱敏，不能据此恢复费率。',
          experimental_design='逐节点暴露计算，Fig2为4534地点；Figs5-6为TTR策略示例。',
          mathematical_difference='本文增加有成本/能力限制的PRE形成和整数形态选择；BOM齐套及风险暴露本身继承既有框架。')
    review.append(z)
write_csv(OUT/'competitor_fulltext_review.csv',review)

# Cross-product coverage prevents an inaccessible competitor being silently omitted.
theorems=['S-T1.1','S-T1.2','S-T1.3','S-T3.1','S-T3.2','S-I1']
comparison=[]
for paper in review:
    for th in theorems:
        status=paper['fulltext_status']
        overlap=difference='BLOCK: full main text unavailable; priority comparison cannot be completed'
        verdict='NOVELTY_UNKNOWN'
        if paper['source_id']=='MA02':
            overlap='共同性/延迟差异化，详见MA02审查行及其具体定位。'
            difference={
              'S-T1.1':'S.02的floor(g/2)来自固定配额两风险均需v；不是该文Eq28的需求基库存费用判据。一般灵活性价值不新。',
              'S-T1.2':'本式含有限K/H和整数目标v；该文p526为无限生产能力，Eq28/40不直接给本费用投影。',
              'S-T1.3':'本结果只允许风险j唯一产品存活，并约束v*sum(r_j)；不等于该文选择共同化阶段k。',
              'S-T3.1':'本式是给定库存、互斥路线剩余产出的恒等式；不等于该文需求分布下的基库存成本式。',
              'S-T3.2':'本严格条件由公共min截断直接推出，不因该文使用不同风险模型而获得原创性。',
              'S-I1':'本对象是改变F后全部库存最优政策的位置集合；该文LCO是产品差异化阶段，不能仅以对象名称不同认定新颖。',
            }[th]
            verdict='GENERAL_MECHANISM_KNOWN; EXACT_GLOBAL_PRIORITY_UNKNOWN'
        if paper['source_id']=='FORD15':
            overlap='BOM/既有库存下的最优中断响应，详见FORD15审查行AppendixA/B。'
            difference={
              'S-T1.1':'本结果比较相同原料政策的适应与固定用途配额；其既有库存响应LP不将这两种信息结构差异作为本闭式。',
              'S-T1.2':'该文s为参数；本研究先以有限K/S和费用决定g/a/b，再取两风险最坏服务，不是直接复制TTR响应LP。',
              'S-T1.3':'一般r_kj与BOM投入继承已有建模；唯一存活产品的fixed总配额结论是特例守恒推论。',
              'S-T3.1':'按响应损失衡量风险已有。给定g/a/b的显式式是局部解算，不构成新的风险评价原则。',
              'S-T3.2':'相同c截断严格排序为基础min运算；本文不把该文Pareto策略算法误称为风险翻转定理。',
              'S-I1':'本例优化前期形成与位置，原文优化给定s后的流。此差异支持问题范围区分，不证明位置切换的优先权。',
            }[th]
            verdict='BOM_AND_EXPOSURE_INHERITED; EXACT_GLOBAL_PRIORITY_UNKNOWN'
        comparison.append(dict(theorem_id=th,source_id=paper['source_id'],source_doi=paper['doi'],fulltext_status=status,
                               source_locator=paper['locator'],overlap=overlap,mathematical_difference=difference,priority_verdict=verdict))
write_csv(OUT/'competitor_theorem_comparison.csv',comparison)

novelty=[
 dict(theorem_id='S-T1.1',classification='DIRECT_COROLLARY',proof_status='VERIFIED_CONDITIONAL',novelty_status='GENERAL_FLEXIBILITY_KNOWN_RESULT; NOT_STANDALONE_NOVEL',
      derivation='互斥两路线、固定原料g，预承诺各至少v故2v≤g；适应分配只需v≤g，公共瓶颈再截断。',
      closest_evidence='MA02 pp530-533 Eq28/40; COMMON04 p421 Corollary1 and pp422-423 Properties2/4/6',
      missing='一般灵活性价值已有研究；不宣称取整特例构成独立理论创新。',disposition='DOWNGRADED_SUPPORTING_LEMMA'),
 dict(theorem_id='S-T1.2',classification='STRUCTURAL_EXTENSION',proof_status='VERIFIED_UNCHANGED_CONDITIONAL_PROOF',novelty_status='NOVELTY_UNKNOWN',
      derivation='有限S/K/H、对称单位需求、无下游前置下，消元得k_min=max(0,v-H,2(v-d)+)及C_min=v+p*k_min。',
      closest_evidence='MA02 unlimited-capacity assumption p526 vs Eq28; COMMON04 p421; POM21 author pp26-27 Theorems3-4',
      missing='DECROIX13/SAWIK21/SANCI22/DUC24/JAOUI26主文未完成；未排除精确阈值先行结果。',disposition='RETAIN_CONDITIONAL_STRUCTURAL_RESULT_NO_PRIORITY_CLAIM'),
 dict(theorem_id='S-T1.3',classification='DIRECT_COROLLARY',proof_status='VERIFIED_CONDITIONAL',novelty_status='NOT_STANDALONE_NOVEL',
      derivation='互斥存活产品j时原料需求r_j*v；fixed需同时预留总量v*sum(r_j)，由配额守恒直接得出。',
      closest_evidence='S-T1.1 algebra; FORD15 pp387-388 BOM constraints',
      missing='不是一般多层多产品同时可达网络定理。',disposition='DOWNGRADED_SUPPORTING_COROLLARY'),
 dict(theorem_id='S-T3.1',classification='DIRECT_COROLLARY',proof_status='VERIFIED_CONDITIONAL',novelty_status='INHERITED_ALLOCATION_IDENTITY; NOT_STANDALONE_NOVEL',
      derivation='给定g/a/b的剩余产出恒等式加共同F/J截断；非新优化方法。',
      closest_evidence='prior T3 allocation; FORD15 AppendixA MT LP pp387-388',
      missing='无对任意多层BOM排序的普遍定理。',disposition='DOWNGRADED_SUPPORTING_IDENTITY'),
 dict(theorem_id='S-T3.2',classification='DIRECT_COROLLARY',proof_status='VERIFIED_CONDITIONAL',novelty_status='COMMON_MIN_TRUNCATION_KNOWN_RESULT',
      derivation='若q_A<q_B，则min(c,q_A)<min(c,q_B)当且仅当c>q_A，c=min(F,J)。',
      closest_evidence='S-T3.1; elementary ordered min operation; CE4/CE5',
      missing='固定政策风险翻转不能推出鲁棒最优政策或位置切换。',disposition='DOWNGRADED_SUPPORTING_COROLLARY'),
 dict(theorem_id='S-I1',classification='APPLICATION_EXTENSION',proof_status='VERIFIED_TWO_INSTANCE_OPTIMAL_SET_WITNESS',novelty_status='NOVELTY_UNKNOWN',
      derivation='B4下改变F=1至2，使服务优先成本次之的全部最优下游量集合由{1}变{0}。',
      closest_evidence='POM21 author pp26-27 Theorems3-4; MA02 pp533-535 LCO; DUC24 fulltext BLOCK',
      missing='无一般位置集合切换阈值；两最优政策风险并列，不能称严格风险翻转导致切换。',disposition='RETAIN_ILLUSTRATIVE_WITNESS_NO_GENERAL_THEOREM_CLAIM'),
]
write_csv(OUT/'revised_novelty_audit.csv',novelty)
contrib=[dict(contribution=z['theorem_id'],classification=z['classification'],disposition=z['disposition'],
              retained_scope=z['derivation'],rejected_scope=z['missing'],novelty_status=z['novelty_status'],
              parameter_admission='CANDIDATE_MECHANISM_ONLY; MERGE_WITH_P0_AND_CASE_SOURCE_REVIEW; NO_FORMAL_FREEZE') for z in novelty]
contrib.extend([
 dict(contribution='GENERAL_COMMONALITY_FLEXIBILITY_IS_NEW',classification='KNOWN_RESULT',disposition='REJECTED_AS_NOVEL_CONTRIBUTION',retained_scope='既有文献背景',rejected_scope='不得以G/专用总成术语差异证明创新',novelty_status='KNOWN_RESULT',parameter_admission='NO_NOVELTY_BASED_ADMISSION'),
 dict(contribution='RISK_FLIP_CAUSES_OPTIMAL_POSITION_SWITCH',classification='NOVELTY_UNKNOWN',disposition='REJECTED_UNPROVED_CAUSAL_CLAIM',retained_scope='CE4/CE5与S-I1的适用边界',rejected_scope='未证明风险排序翻转与最优位置切换的因果链',novelty_status='NOT_ESTABLISHED',parameter_admission='REJECT_AS_CONFIRMED_MECHANISM'),
 dict(contribution='INTEGRATED_GENERAL_THEORY',classification='NOVELTY_UNKNOWN',disposition='REJECTED_AS_ESTABLISHED_GENERAL_THEORY',retained_scope='统一叙述链与受限结构结果',rejected_scope='没有一般BOM/时序/费用下联合阈值或整体优先权证明',novelty_status='NOVELTY_UNKNOWN',parameter_admission='CANDIDATE_ONLY_NO_FREEZE'),
])
write_csv(OUT/'revised_contribution_boundary.csv',contrib)
dump('evidence/fulltext_access_observations.json',dict(date='2026-12-06',full_main_text_review_count=2,
 full_main_text_ids=['MA02','FORD15'],blocked_main_text_ids=['DECROIX13','SAWIK21','SANCI22','DUC24','JAOUI26'],
 format='Public author-uploaded full article text read through web; no local PDF/body SHA available; NOT an abstract review',
 author_provenance={'MA02':'Liming Liu; upload 2019-01-08; journal pages523-538; article body through references',
                    'FORD15':'Yehua Wei; upload2015-12-09; journal pages375-390; AppendixA/B and references present'},
 limitations=['Text extraction of mathematical glyphs imperfect; complex equations described by locator rather than falsely transcribed',
              'Five main texts remain BLOCK; online appendix or dissertation is not substituted for final main text',
              'No local fulltext checksum fabricated; source PDFs not redistributed in PR']))
print('2 full main text technical reviews; 5 BLOCK; 42 competitor/theorem rows; 6 theorem verdicts')

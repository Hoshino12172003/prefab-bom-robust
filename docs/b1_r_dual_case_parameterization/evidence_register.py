"""Source-bounded literature methods and fourteen case-A admission decisions."""
import json,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import OUT,ROOT,ORIGINAL,rows,table,dump,sha,SOURCE,EXPECTED,URL

Q21=Path('E:/文献阅读/文献引用/EJOR/Optimisation model for multi-item multi-echelon supply chain.pdf')
POM=ORIGINAL/'docs/b1_architecture_refinement/sources/POM21_author.pdf'
COMMON=ORIGINAL/'docs/b1_automotive_network_architecture/sources/COMMON04.pdf'
toyota='https://global.toyota/en/newsroom/corporate/35741389.html'
toyota_recovery='https://global.toyota/en/newsroom/corporate/36347205.html'
LME='https://www.lme.com/en/market-data/reports-and-data/lme-official-prices'
BATPAC='https://www.energy.gov/cmei/vehicles/advanced-battery-development-system-analysis-and-testing'
EURO='https://ec.europa.eu/eurostat/web/transport/information-data/road-transport'
manual='https://www.kirchhoff-automotive.com/huEN/company/purchasing/downloads/north-america?did=309&download=KA_SUPPLIER_Logistics_Manual__V_1.3_01.pdf&no_cache=1'
FIELDS=['parameter_id','symbol','value','unit','case_id','source_type','source_title','DOI','URL','page','table_or_equation',
 'source_file','source_sha256','derivation_formula','engineering_rationale','design_rationale','base_value','sensitivity_range','applicability','validation_status']

def main():
    methods=[
      dict(id='Q21',DOI='10.1016/j.ejor.2020.08.005',URL='https://doi.org/10.1016/j.ejor.2020.08.005',
       status='FULLTEXT_PARAMETER_SECTIONS_READ',file=str(Q21),sha=sha(Q21),page='152-155',locator='Tables6-8; Section4.7; Eq17',
       method='由系统导出确定网络/需求分布，并用模拟补齐不完整库存及历史流；计划流量可按Eq17固定。',
       value='day=one period; example40 is not found as same SKU/date/value in this XLSB',
       transfer='使用原工作簿逐行物料、订单、能力与lead；不从论文示例替换原值。',restriction='不是全部字段未经处理的企业观测；无本研究费用/PRE/风险校准。'),
      dict(id='MA02',DOI='10.1016/S0377-2217(01)00314-9',URL='https://www.researchgate.net/publication/223343743_Commonality_and_postponement_in_multistage_assembly_systems',
       status='FULLTEXT_PARAMETER_SECTIONS_READ',file='',sha='',page='526-527;530-535',locator='Eq5,25-28,40-45; Section6',
       method='先定义需求、费用、采购/加工提前期和局部服务，再用同参数与递增提前期特例分析。',value='NO_DIRECT_CASE_VALUE_BORROWED',
       transfer='借鉴量纲分列与费用/提前期单独变化的方法。',restriction='无限产能和需求风险不同；不移植费用率或概率。'),
      dict(id='COMMON04',DOI='10.1287/mnsc.1030.0197',URL='https://www.kellogg.northwestern.edu/faculty/vanmieghem/htm/pubs/VanMieghem2004_MS_Commonality.pdf',
       status='FULLTEXT_PARAMETER_SECTIONS_READ',file=str(COMMON),sha=sha(COMMON),page='420-423',locator='Section2; Eq1-5; Properties1-6',
       method='分别定义投入矩阵、需求分布与增量财务项，分析共用/专用投入。',value='NO_DIRECT_CASE_VALUE_BORROWED',
       transfer='用明确投入矩阵与费用口径构造候选，不依靠相近术语。',restriction='其单位BOM与本研究非单位系数不同，且本核心无货币缺货罚金。'),
      dict(id='POM21',DOI='10.1111/poms.13286',URL='https://doi.org/10.1111/poms.13286',
       status='FULLTEXT_PARAMETER_SECTIONS_READ',file=str(POM),sha=sha(POM),page='author PDF9,17,26-27',locator='Table1; Eq9-12; Theorems3-4',
       method='归一化终端需求mu=1，分别登记库存、能力、持有及预留费用，并检验近似和定位变化。',value='mu=1 is author normalization; NOT a case-B demand estimate',
       transfer='只借鉴归一化/量纲与边界敏感性；B的需求2是预先设计。',restriction='不用该文penalty值或药品费用校准汽车；不判断本理论优先权。'),
      dict(id='FORD15',DOI='10.1287/inte.2015.0804',URL='https://www.researchgate.net/publication/283274831_Identifying_Risks_and_Mitigating_Disruptions_in_the_Automotive_Supply_Chain',
       status='FULLTEXT_PARAMETER_SECTIONS_READ',file='',sha='',page='378;387-388',locator='TablesA.1/A.2; AppendixA/B',
       method='已有库存、能力、BOM和TTR作为响应模型输入；不要求先估中断概率。',value='NO_UNMASKED_ENTERPRISE_COST_EXTRACTED',
       transfer='风险日历与既有库存分开登记，且不伪造概率。',restriction='作者公开文本可读，源PDF未取得，无虚构SHA。'),
    ]
    p0=rows(ROOT/'docs/b1_r_p0_classification_literature/competitor_fulltext_review.csv')
    for z in p0:
        if z['fulltext_status']=='BLOCK':methods.append(dict(id=z['source_id'],DOI=z['doi'],URL=z['url'],status='BLOCK',file='',sha='',page='UNKNOWN',locator='FULL_MAIN_TEXT_UNAVAILABLE',method='UNKNOWN',value='UNKNOWN',transfer='NONE',restriction='不从摘要、附录或片段推断具体参数。'))
    table('literature_parameter_extraction.csv',methods)
    # Each topic gets its own source chain and independent design option; a proxy
    # never changes a missing observed value into PASS_SOURCE.
    topics=[
      ('order_release','r_o','day',manual,'publication date UNKNOWN; v1.3_01; search-visible p5 Section3.3.1',
       '原表只有需求日期，供应商排程释放不等于本数据VIN释放。',
       'all_at_1 or max(1,due_relative-L_design)', '[all_at_1,due_minus_1,due_minus_longest_path]',
       'automotive supply chain order release dates frozen horizon inventory Quetschlich Moetz Otto 2021'),
      ('normal_plan','fbar','item/day','https://doi.org/10.1016/j.ejor.2020.08.005','p154 Eq17; workbook max_flow_* planned_flow',
       '原论文固定计划流量；原XLSB名称不能自动解释为可放松上界。Eq17示例数值未在本原件同键定位。',
       'FIXED mapping candidate; UPPER only separate DESIGN', '[FIXED,UPPER]',
       'automotive supply chain order release dates frozen horizon inventory Quetschlich Moetz Otto 2021'),
      ('PRE_capacity','K_pre','batch/window',URL,'12 sheet inventory; arcs/operations/capacity_at_arc',
       '正常日能力不证明专门准备时段或可用配额；PRE历史未给。',
       'K_pre=floor(eta*W*c_normal), eta chosen not estimated', 'eta=[0,1/4,1/2,1]; W=[0,20,21,22,23]',
       'automotive supplier preparation capacity prebuild inventory storage capacity public data'),
      ('shared_storage','C_n','volume/load unit',URL,'products transportation_size_s all0; initial_inventories max_inventory',
       'SKU上限不是共享库容；零体积字段不是测得零体积。',
       'v_s=abstract conserved atoms only for DESIGN; C_n=gamma*input_mass_bound', 'gamma=[1/2,1,3/2]; real volumes=NULL',
       'automotive supplier preparation capacity prebuild inventory storage capacity public data'),
      ('procurement_cost','c_G','currency/item',LME,'live official price methodology; USD/tonne, not quote for anonymized SKU',
       '金属基准缺质量、成分、加工/合同溢价，不能转成匿名组件采购价。',
       'numeraire c_G=1; component ratios E design', 'ratio=[1/4,1/2,1,2]',
       'site:lme.com aluminium cash price US dollars tonne physical premium'),
      ('incremental_processing_cost','p_a','currency/batch',BATPAC,'bottom-up model methodology; publication date UNKNOWN',
       'BatPaC需电芯设计/产量/工艺；匿名SKU及实际加工费用未给。',
       'p_a=labor_hours*wage + energy*tariff + incremental_consumables; missing inputs stayNULL', 'normalized ratio=[0,1/4,1,2]',
       'site:energy.gov BatPaC 5.0 manufacturing costs battery pack model Argonne'),
      ('transport_cost','t_a','currency/batch',EURO,'available units tonnes/tonne-km/vehicle-km; publication date UNKNOWN',
       '运输统计是流量而非本网络费率；距离、重量、装载率和合同未知。',
       't_a=distance_km*mass_t*rate_per_tkm/load_factor; no inputs invented', 'normalized ratio=[0,1/4,1/2,1]',
       'site:ec.europa.eu eurostat road freight transport tonne kilometres 2024'),
      ('holding_cost','h_s','currency/item/day','https://doi.org/10.1111/poms.13286','authorPDF9 Table1; PDF17 Eq9-12',
       '文献提供方法，不提供匿名汽车组件持有率。',
       'h_s=c_acquisition*r_annual/365 + storage_daily; r and storage unknown forA', 'normalized h=[0,1/100,1/4]',
       'automotive component procurement processing transportation holding costs dataset public'),
      ('budget','B','currency/window',URL,'workbook has no research preparation-budget column',
       '源成本和管理预算缺失；不能把能力配额当货币预算。',
       'B=beta*B_ref; B_ref=sum(raw acquisition + incremental PRE reference flows)', 'beta=[0,1/2,1,3/2,2]',
       'automotive component procurement processing transportation holding costs dataset public'),
      ('supply_loss','delta_S','fraction',toyota,'2021-08-19 production-suspension table',
       '公开停线可证明供应不足的事件；无法识别匿名供应资源的短缺比例。',
       'delta in[0,1]; capacity=floor(cbar*(1-delta))', 'delta=[0,1/2,1]',
       'site:global.toyota production plan September 2021 parts suppliers semiconductor'),
      ('processing_loss','delta_P','fraction',toyota,'2021-08-19 plant/line suspension dates',
       '已知线停产日期不等于本匿名工厂加工资源剩余能力。',
       'capacity=floor(cbar*(1-delta_P))', 'delta=[0,1/2,1]',
       'automotive supply chain disruption resource capacity recovery duration production transport case official'),
      ('transport_loss','delta_D','fraction',EURO,'road freight units and coverage, not disrupted-arc rates',
       '年度运输量不能定位风险事件下弧容量损失。',
       'capacity=floor(cbar*(1-delta_D))', 'delta=[0,1/2,1]',
       'automotive supply chain disruption resource capacity recovery duration production transport case official'),
      ('risk_duration','D','day',toyota,'2021-08-19 explicit plant/line dates',
       '可定位外部事件时间范围，不能标定原2020匿名网络的中断持续时间。',
       'D in[1,H]; preserve full loss beyond horizon as control', 'D=[1,2,H]',
       'automotive supply chain disruption resource capacity recovery duration production transport case official'),
      ('recovery','rho','fraction/day',toyota_recovery,'2021-11-12 all14plants/28lines normal in December statement',
       '宏观恢复披露不识别逐节点逐日斜率。',
       'step or 2-day ramp: lost(t)=delta*max(0,1-(t-D)/2) after D', '[STEP,RAMP2]',
       'site:global.toyota production plan September 2021 parts suppliers semiconductor'),
    ]
    current=[];log=[]
    for name,symbol,unit,url,location,limit,formula,sensitivity,query in topics:
        r={k:'' for k in FIELDS}
        r.update(parameter_id='A_'+name,symbol=symbol,value='NULL',unit=unit,case_id='AUTOMOTIVE_BTO_SEMI_EMPIRICAL_CANDIDATE',
          source_type='MISSING_CASE_VALUE; EXTERNAL_METHOD_OR_ANCHOR_ONLY',source_title=location,DOI='10.1016/j.ejor.2020.08.005' if name=='normal_plan' else '',
          URL=url,page=location,table_or_equation=location,source_file=str(Q21) if name=='normal_plan' else str(SOURCE) if url==URL else '',
          source_sha256=sha(Q21) if name=='normal_plan' else EXPECTED if url==URL else '',
          derivation_formula=formula,engineering_rationale=limit,design_rationale='候选方案单独记录，未升级为观测参数。',
          base_value='NULL',sensitivity_range=sensitivity,applicability='A physical numeric calibration remains unresolved',
          validation_status='CONDITIONAL' if name=='normal_plan' else 'BLOCK')
        current.append(r)
        log.append(dict(parameter_topic=name,query=query,source_URL=url,location=location,access_date='2026-12-06',
           case_value_found=False,resolution=limit,candidate_design_formula=formula,admission=r['validation_status']))
    table('automotive_parameter_evidence.csv',current)
    table('automotive_unresolved_parameters.csv',current)
    table('evidence/parameter_source_search_log.csv',log)
    overlays=[dict(parameter_id=r['parameter_id'],observed_value=None,candidate_rule=r['derivation_formula'],
      sensitivity_range=r['sensitivity_range'],status='DESIGN_OPTION_NOT_ENTERPRISE_CALIBRATION',source_limitation=r['engineering_rationale']) for r in current]
    dump('automotive_design_options.json',dict(status='CANDIDATE_ONLY; no complete numeric automotive instance',options=overlays))
    dump('evidence/literature_summary.json',dict(fulltext_parameter_reviews=sum(r['status']=='FULLTEXT_PARAMETER_SECTIONS_READ' for r in methods),
      blocked_main_texts=[r['id'] for r in methods if r['status']=='BLOCK'],direct_literature_numeric_assignments=0,
      official_sources_do_not_identify_case_parameters=True))
    print('14 separate case-A evidence chains; 114 inherited families retained; 5 accessible parameter-method reviews')
if __name__=='__main__':main()

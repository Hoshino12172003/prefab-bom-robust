"""Aggregate source-bounded research decisions and verify the independent deliverables."""
import csv,hashlib,json,subprocess
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(n,v):(OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def md(n,v):(OUT/n).write_text(v.strip()+'\n',encoding='utf-8')
if __name__=='__main__':
    b=read(OUT/'B_decision.json');c=read(OUT/'C_decision.json');d=read(OUT/'D_decision.json')
    assert read(OUT/'physical_acceptance_checks.json')['passed'] and read(OUT/'historical_integrity.json')['passed']
    assert read(OUT/'historical_integrity_after.json')['passed']
    assert read(OUT/'verification/decision_enumeration_checks.json')['passed']
    registry=rows(OUT/'parameter_evidence_register.csv');assert len(registry)==c['parameter_definition_count']==139
    assert dict(Counter(x['evidence_grade'] for x in registry))==c['parameter_evidence_grade_distribution']
    checked=0
    for row in registry:
        path=row['raw_file_path'];digest=row['raw_file_sha256']
        if path not in ('','NULL') and digest not in ('','NULL'):
            p=Path(path);p=p if p.is_absolute() else ROOT/p
            assert p.is_file() and sha(p)==digest,(row['parameter_id'],path);checked+=1
    assert checked==c['parameter_traceable_count']==55
    prior=ROOT/'docs/b1_p1_execution_extension/sha256_manifest.csv'
    assert all(sha(ROOT/r['path'])==r['sha256'] for r in rows(prior))
    freeze=read(OUT/'frozen_physical_core_identity.json')
    for item in freeze['core_files']:assert sha(ROOT/item['path'])==sha(ROOT/item['snapshot'])==item['sha256']
    assert len(rows(OUT/'literature_search_log.csv'))==d['LITERATURE_SEARCH_COUNT']==19
    literature=rows(OUT/'core_literature_matrix.csv');assert len(literature)==d['registered_sources']==17
    conclusions=dict(
        A_ROUTE_DECISION='SCOPED_PHYSICAL_CORE_FROZEN',B_ROUTE_DECISION=b['B_ROUTE_DECISION'],C_ROUTE_DECISION=c['C_ROUTE_DECISION'],
        D_ROUTE_DECISION='ITEMWISE_CLASSIFICATION_NOT_BLANKET_NOVELTY_PASS',
        FULL_SMALL_INSTANCE_INDEPENDENT_ACCEPTANCE='PASS_35_INSTANCES_213_ORIGINAL_PLUS8_EXACT_Q',
        PHYSICAL_CORE_FREEZE_STATUS=freeze['status'],PHYSICAL_CORE_APPLICABILITY_SCOPE=freeze['certified_scope'],
        MTS_INCLUDED_IN_FREEZE=False,NORMAL_PREPARATION_RESOURCE_COMPETITION='DEDICATED_NET_QUOTA_ONLY_NOT_FULL_NORMAL_SCHEDULE',
        ORIGINAL_AUTOMOTIVE_SHARED_BOM_STATUS='A_CROSS_VIN_COMPONENT_SHARING_SUPPORTED; B_BOTTOM_COMPONENT_TO_MULTIPLE_DISTINCT_ASSEMBLIES_NOT_OBSERVED',
        PARAMETER_DEFINITION_COUNT=c['parameter_definition_count'],PARAMETER_VALUE_COUNT=c['parameter_value_count'],
        PARAMETER_VALUE_COUNT_UNIT=c['parameter_value_count_definition'],PARAMETER_TRACEABLE_COUNT=checked,
        PARAMETER_SOURCE_COVERAGE=c['parameter_source_coverage'],PARAMETER_EVIDENCE_GRADE_DISTRIBUTION=c['parameter_evidence_grade_distribution'],
        PARAMETER_CALIBRATION_STATUS=c['PARAMETER_CALIBRATION_STATUS'],PARAMETER_CALIBRATION_COVERAGE=None,
        PARAMETER_CALIBRATION_COVERAGE_NOTE='Per-family calibrated numerator not established; no complete compiled B1 case. Do not reinterpret whole-case completion0 as139 families having zero usable data.',
        PARAMETER_COVERAGE_DENOMINATOR='139 definition families, not scalar elements or independent samples',
        UNRESOLVED_CRITICAL_PARAMETERS=c['unresolved_critical_parameters'],REAL_CASE_PARAMETER_STATUS=c['REAL_CASE_PARAMETER_STATUS'],
        REAL_CASE_CLASSIFICATION=c['REAL_CASE_CLASSIFICATION'],
        PARAMETRIC_SHARED_BOM_CLASSIFICATION='D_PARAMETERIZED_MECHANISM_CASE',
        FINITE_ENUMERATION_WITNESS_CLASSIFICATION='E_SYNTHETIC_VERIFICATION_ONLY',
        LITERATURE_SEARCH_COUNT=d['LITERATURE_SEARCH_COUNT'],LITERATURE_FULLTEXT_REVIEW_COUNT=d['LITERATURE_FULLTEXT_REVIEW_COUNT'],
        LITERATURE_FULLTEXT_REVIEW_UNIT=d['fulltext_review_unit'],ABSTRACT_ONLY_COUNT=d['ABSTRACT_ONLY_COUNT'],
        CLOSEST_PAPER_COMPARISON_STATUS=d['CLOSEST_PAPER_COMPARISON_STATUS'],CONTRIBUTION_BOUNDARY_STATUS=d['CONTRIBUTION_BOUNDARY_STATUS'],
        RETAINED_CONTRIBUTIONS=d['RETAINED_CONTRIBUTIONS'],DOWNGRADED_CONTRIBUTIONS=d['DOWNGRADED_CONTRIBUTIONS'],
        REJECTED_CONTRIBUTIONS=d['REJECTED_CONTRIBUTIONS'],CONTRIBUTION_CLASSIFICATION=d['contribution_classification'],
        PUBLIC_BUDGET_SCOPE_STATUS=d['PUBLIC_BUDGET_SCOPE_STATUS'],HISTORICAL_FILES_UNCHANGED=True,FROZEN_CORE_UNCHANGED=True,
        NEW_GUROBI_INITIALIZATIONS=0,NEW_OPTIMIZE_CALLS=0,ML_FITS=0,EXECUTION_AUTHORIZED=False,
        B0_FULL_FEASIBLE_REGION_EQUIVALENCE='NOT_ESTABLISHED',FINAL_PAPER_MODEL_FROZEN=False,
        NOVELTY_STATUS='NOVELTY_UNKNOWN',
        research_history_rows=len(rows(OUT/'research_history_inheritance.csv')),
        unresolved_fulltexts=['Ford2022 main','C&IE2024 main','EJOR2026 main','other ABSTRACT_ONLY entries'],
        new_decision_solver_implemented=False,real_case_solver_validation=False)
    for key in ['T1_MATHEMATICAL_STATUS','T2_MATHEMATICAL_STATUS','T3_MATHEMATICAL_STATUS','CANDIDATE_T4_STATUS',
        'DECISION_FLEXIBILITY_IDENTIFIABLE','REGRET_FORMULATION_VALID','NONTRIVIAL_DECISION_VALUE_POTENTIAL','MINIMAL_PILOT_READINESS']:
        conclusions[key]=b[key]
    for key in ['T1_NOVELTY_STATUS','T2_NOVELTY_STATUS','T3_NOVELTY_STATUS','CANDIDATE_T4_NOVELTY_STATUS','REGRET_METHOD_NOVELTY_STATUS']:
        conclusions[key]=d[key]
    save('integrated_research_decision.json',conclusions)
    md('integrated_research_report.md','''
# B1-R综合研究审计

日期2026-12-05，全部研究工作保存在D盘当前仓库的独立目录。四线分别判定，不能用一个PASS覆盖数据、理论与原创性。执行授权false；新增Gurobi初始化0、optimize0、ML0，未改历史221次结果、原213协议、35答案或原物理核心。

## A：已认证实现子类冻结

本轮逐调用复核221次实际记录/MPS/物理事件重放及关闭授权，35例和8个固定PRE精确Q结果保持。20,884项历史SHA匹配。以核心13个源文件和原数学规格的内容寻址副本建立冻结身份；是未提交工作区的字节冻结，不是Git发布，也不是最终论文模型冻结。

冻结范围是有限有界整数BTO、固定日内子事件、专用/净准备配额和单偏移正PRE资源核。MTS不支持，不能列为认证成功；完整正常生产与准备生产的内生竞争没有实现。风险后正常活动/库存及共享资源存在，不等于企业全面运营模型。详见scoped_physical_core_freeze.md。

## B：完成数学候选规格，限条件推进

给出Adaptive-use和Fixed-use的同物理政策/分别重新优化比较；固定用途只约束保护来源，不能限制正常来源。原父批次的累计floor释放不能在拆用途后分别取floor，避免改变风险。一般多投入联产的来源着色及配套仍需证明，主见证是明确的受限子类。

P1—P10分别提供证明、条件、反例和分类。严格M3以V>=V*、C<=C*约束时，仅在M0词典序最优面内筛选。服务/成本不变的后悔改善只能是最优面筛选，不是新服务—成本前沿。若所有Q*(w)相同，则R=c-V，两主准则等价。已认证左右政策翻转不能推出后悔有增量：共同父域的联合政策达到Q=(3,3)、后悔0。另以独立物理微例展示准则可分离、同最优面的后悔差异，但不主张一般定理或已知新方法。

不完全追索下必须先冻结先见基准域：共同鲁棒可行域的基准与只要求单情景可行的自然先见基准不同。建议主比较固定共同域，另一解释单列敏感性，不能混用。M3扩展delta/epsilon是管理偏好，不是企业观测。尚未建立通用新T4。

实际重跑3类有限政策枚举，并有FLEX1用途额度辅助穷尽和手算反例。24次未来候选调用仅为待审草案，结构消融未完全定义的额度保留NULL；本轮不实施新决策优化器、不授权求解。B线CONDITIONAL_GO。

## C：实际取证完成，真实实例闭合仍BLOCK

重读原XLSB全部12表，143,928个数据行建立sheet/原行/字段及整行SHA索引。172,819个非ID数值单元含日期和重复时期，不是独立样本。139个定义族包含原字段、模型输入、设计/偏好及控制参数；55/139=39.5683%具有本地原件SHA链。分布A49、B2、C1、D3、E8、BLOCK76；E级设计理由不计为真实原件链。来源填充52族也不是52个已校准可运行B1参数，完整实例赋值尚未闭合。

新阅读5项官方来源、保存4项可下载原件，并重新读取2份既有ANL原PDF。Toyota停线/恢复事实、Maersk远洋行业运力估计、IEA电池价值只能按适用范围作为外部证据；不据此填当前Pack损失率或T1-OEM陆路运力。IEA本地下载失败保留NULL文件/SHA。全部来源、位置、单位、迁移限制和下载状态列于参数与来源表，不把行业均价当组件成本或加工增量。

原28,000订单、3,003 BEV/28组、12节点11弧和原BOM结构可追溯。论文70/490与XLSB294/2058之4.2差异只在对应记录比较，Eq17等式40与公开上界22独立列出；不整体除4.2。建议公开XLSB原值作为主数据版本，论文图示版本单独维护，不能混为同一实证口径。原1552缺口等关键目标复现不等于全部原文/数据完全等价。

真实案例性质为B：真实公开结构及部分公开参数，且原公开数据也不能全部视为企业实测。BTO释放、计划等式/上界解释、未来供给、准备资源/库容、增量成本、真实预算、资源级风险仍缺关键证据；C线BLOCK。独立参数化共享BOM案例必须保持单独身份，不得替代原案例真实结构。

## D：实际检索及贡献边界

19条检索查询、17篇登记文献、14次元数据请求（含失败记录）；实际复审6份不同PDF的明确模型/命题/实验设计章节，另1篇HTML公式。该计数不等于逐页/全部附录审阅。5篇仅摘要；Ford22、C&IE24、EJOR26等核心主文缺口未关闭，不能据此断言对方不存在相同性质。

Delage已有两阶段后悔重构；COMMON04已有事前共同组件库存与事后分配/采用阈值；POM21已有串联库存与产能的替代互补；T2取整/cover/资源界多属经典支撑。C9损失分解不作为原创定理，C10后悔目标本身降级应用/最优面筛选；C3完整正常资源竞争在当前实现没有足够支撑。C2形成可达性、C5阈值、C8迁移及C11/C12准则分离仅保留限域候选，仍需最近似全文和非平凡数学结果，不宣称世界首次。

企业准备预算不构成公共预算研究创新，不改变为公共项目。建议论文保留可复现物理形成框架和限域机制，后悔方法只有通过共享/BOM消融证明独立价值才保留为主贡献，否则作为辅助评价或删除。

## 下一轮最小任务

先人工确认：BTO冻结范围、先见基准域、Fixed-use来源标签及释放合同。冻结24个草案调用的具体实例/目标/资源/预期，补完未定义消融；先用已有有限枚举筛除仅因最优面坏代表造成的假增益。随后才可申请有限数值认证。

参数方面优先补BTO释放/正常计划模式/初始与未来供给边界，以及专用准备资源和增量成本资格；如只开展参数化研究，分别声明设计来源，不承诺真实货币节约。文献方面优先关闭Ford/C&IE/EJOR最近似主文，逐公式检查C5/C8/C11/C12，暂不升级NOVELTY_UNKNOWN。

已完成限定范围核心冻结、数学候选规格、实际资料提取与负面贡献审查；未完成真实企业完整校准、一般理论原创性认证或新决策方法实现。全部结果提交人工审阅，本轮停止。
''')
    required=['physical_core_independent_acceptance.md','scoped_physical_core_freeze.md','frozen_physical_core_identity.json',
        'decision_flexibility_formulation.md','t1_t2_t3_theorem_audit.md','regret_decision_formulation.md','candidate_theorem_proofs.md',
        'counterexample_register.md','decision_fusion_pilot_design.csv','algorithm_compatibility_audit.md','complete_parameter_inventory.csv',
        'parameter_evidence_register.csv','source_document_register.csv','original_case_parameter_conflicts.md','economic_parameter_calibration.md',
        'risk_parameter_calibration.md','preparation_capacity_calibration.md','real_case_parameter_candidate_config.json',
        'parameter_sensitivity_design.csv','unresolved_parameter_blockers.md','parameter_source_coverage_report.md',
        'literature_search_log.csv','core_literature_matrix.csv','closest_paper_fulltext_comparison.md','theorem_novelty_comparison.csv',
        'contribution_boundary_audit.csv','research_gap_assessment.md','rejected_or_downgraded_contributions.md','proposed_paper_contributions.md',
        'public_budget_scope_boundary.md','research_history_inheritance.csv','integrated_research_decision.json','integrated_research_report.md']
    assert all((OUT/n).is_file() for n in required)
    md('delivery_index.md','# 综合研究交付索引\n\n优先阅读integrated_research_report.md及integrated_research_decision.json。\n\n'+
        '\n'.join(f'{i}. [{name}]({name})' for i,name in enumerate(required,1))+'''

34. sha256_manifest.csv：全部本轮文件SHA，不含自身。
35. delivery_index.md：本索引。

支持证据：frozen_core_snapshot/是原核心字节副本；verification/有221调用独立读取脚本、有限枚举与24调用待审草案；evidence/parameter/有原表行级索引gzip、硬编码清单、原始官方资料及提取脚本；evidence/literature/有原始PDF、文本、元数据和检索记录。既有PDF引用原路径，无重复下载声明。

阅读范围：historical_document_catalog.json只表示3,835份历史文档身份目录，并非逐式阅读了全部历史。research_history_inheritance.csv为48条主要研究分支/子阶段继承记录，明确原结果不直接迁移为B1证据。

三个分支B_decision/C_decision/D_decision及综合机器判定互相可追溯。C分支的0表示尚无闭合的完整真实B1实例赋值；逐定义族的已校准分子没有得到独立认证，综合校准比例保持NULL，不能把整例未完成误称为139族全部没有可用数据。所有BLOCK/UNKNOWN、未取得主文和NULL均保留。

本轮没有启动Gurobi、optimize或ML，没有实施后悔优化器，没有修改历史221结果，没有正式汽车实验；执行授权false。后续候选与被冻结核心隔离，须人工审阅及另行授权。
''')
    status=subprocess.check_output(['git','-c','core.quotepath=false','status','--porcelain','--untracked-files=all'],cwd=ROOT)
    (OUT/'workspace_after.txt').write_bytes(status)
    files=sorted(p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='sha256_manifest.csv')
    with (OUT/'sha256_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['path','sha256','bytes']);w.writeheader()
        w.writerows(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in files)
    print(json.dumps(dict(A=conclusions['A_ROUTE_DECISION'],B=conclusions['B_ROUTE_DECISION'],C=conclusions['C_ROUTE_DECISION'],
        parameter_definitions=139,local_hash_traceable=55,searches=19,PDF_target_section_reviews=6,
        required_files=35,manifest_entries=len(files),new_optimize=0,ML_fits=0),ensure_ascii=False,indent=2))

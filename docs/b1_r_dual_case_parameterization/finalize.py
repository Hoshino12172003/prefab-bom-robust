"""Assemble joint readiness and hash manifest; never change P0 or case inputs."""
import json,platform,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import OUT,ROOT,dump,table,rows,sha
v=json.loads((OUT/'evidence/validation_summary.json').read_text(encoding='utf-8'))
g=json.loads((OUT/'evidence/generation_summary.json').read_text(encoding='utf-8'))
lit=json.loads((OUT/'evidence/literature_summary.json').read_text(encoding='utf-8'))
p0path=ROOT/'docs/b1_r_p0_classification_literature/p0_readiness_gate.json'
p0=json.loads(p0path.read_text(encoding='utf-8'))
assert v['passed'] and v['P0_THEORY_UNCHANGED'] and not p0['EXECUTION_AUTHORIZED']
gate=dict(identity='B1_R_DUAL_CASE_PARAMETERIZATION_20261206',
 base_commit='70691e290ba75e713c73567899843f57d62a65b4',branch='codex/b1-r-dual-case-parameterization-20261206',
 AUTOMOTIVE_SOURCE_COVERAGE=dict(sheets_verified=12,sheets_total=12,inherited_P0_families=114,
   PASS_SOURCE=42,PASS_DERIVATION=3,CONDITIONAL=32,BLOCK=37,
   caveat='Source location coverage is not enterprise observation or economic calibration coverage'),
 AUTOMOTIVE_REAL_PARAMETER_COVERAGE=None,
 AUTOMOTIVE_REAL_PARAMETER_COVERAGE_REASON='No qualified empirical-calibration denominator; source is real-business-based and simulation-completed',
 AUTOMOTIVE_BLOCK_COUNT=37,
 AUTOMOTIVE_BLOCK_COUNT_UNIT='inherited P0 definition families; 14 new applicability topics are a separate, overlapping denominator',
 PARAMETERIZED_CASE_COMPLETENESS=dict(assigned=3,required=3,missing_numeric_values=0),
 PARAMETERIZED_PARAMETER_TRACEABILITY=dict(traced=g['numeric_leaves'],total=g['numeric_leaves'],unit='instantiated numeric leaves including repeated risk calendars'),
 PARAMETERIZED_PHYSICAL_VALIDITY='PASS_3_STATIC_CASES; NO_OPTIMUM_OR_EMPIRICAL_EFFECT_CLAIM',
 LITERATURE_PARAMETER_REVIEW_COUNT=lit['fulltext_parameter_reviews'],
 LITERATURE_REVIEW_COUNT_SCOPE='5 accessible fulltext parameter-method reviews; not 5 newly acquired competing main texts',
 LITERATURE_BLOCK_IDS=lit['blocked_main_texts'],
 DIRECT_LITERATURE_NUMERIC_ASSIGNMENTS=0,
 DESIGN_PARAMETER_COUNT=g['design_numeric_leaves'],DERIVED_PARAMETER_COUNT=g['derived_numeric_leaves'],
 PARAMETER_COUNT_UNIT='instantiated numeric leaves; D is derived from explicit E assumptions, not observed data',
 UNRESOLVED_PARAMETER_COUNT=dict(automotive_BTO_assignment_topics=14,inherited_P0_BLOCK_families=37,parameterized_missing_numeric_leaves=0),
 AUTOMOTIVE_CASE_READINESS='BLOCK_REAL_BTO_CALIBRATION; COMPLETE_SOURCE_MANIFEST_WITH_NULLS',
 MECHANISM_CASE_READINESS='STATIC_CANDIDATES_READY_FOR_JOINT_REVIEW; NO_FORMAL_FREEZE',
 NEXT_FINITE_EXPERIMENT_ADMISSION='NOT_GRANTED; P0 competing-main-text and case-provenance joint review remains required',
 P0_GATE_FILE=str(p0path.relative_to(ROOT)).replace('\\','/'),P0_GATE_SHA256=sha(p0path),
 P0_CLASSIFICATION_INHERITED='Four disjoint forms; cross-location dedicated with g=0 is PURE_DEDICATED',
 P0_ORIGINALITY_REASSESSMENT_PERFORMED=False,P0_FILES_UNCHANGED=v['P0_THEORY_UNCHANGED'],
 FORMAL_PARAMETER_SCHEME_FROZEN=False,
 HISTORICAL_FILES_UNCHANGED=v['HISTORICAL_FILES_UNCHANGED'],FROZEN_BTO_CORE_UNCHANGED=v['FROZEN_BTO_CORE_UNCHANGED'],
 NEW_GUROBI_INITIALIZATIONS=v['execution_counts']['NEW_GUROBI_INITIALIZATIONS'],
 NEW_OPTIMIZE_CALLS=v['execution_counts']['NEW_OPTIMIZE_CALLS'],ML_FITS=v['execution_counts']['ML_FITS'],
 EXECUTION_AUTHORIZED=False,
 execution_scope='Only read-only source extraction, candidate generation and static given-schedule checks completed',
 draft_PR_required=True,merge_authorized=False)
dump('case_readiness_gate.json',gate)

(OUT/'parameter_validation_report.md').write_text(f'''# 参数静态验证与验收

3/3机制候选完整赋值，通过冻结schema及独立物料原子守恒、PRE可达性、BTO订单时序、资源配额、共享仓容、单位和预算检查。24个故意错误配置全部拒绝。给定保护日程在所有已声明情景的资源日历下合法；它们不是求出的最优结果，也不是正式实验。

参数逐JSON指针核对{g['numeric_leaves']}项数值叶，覆盖全部配置数值；其中E设计{g['design_numeric_leaves']}项、D推导{g['derived_numeric_leaves']}项。重复情景日历中的相同数值按赋值位置计数，不表示这么多个独立假设。D的上游假设仍为设计，PASS_DERIVATION不表示企业观测。

| 验收字段 | 结果 |
|---|---|
| AUTOMOTIVE_SOURCE_COVERAGE | 12/12表；原114族中42 PASS_SOURCE、3 PASS_DERIVATION、32 CONDITIONAL、37 BLOCK |
| AUTOMOTIVE_REAL_PARAMETER_COVERAGE | NULL，缺合格校准分母，不能以42/114冒充 |
| AUTOMOTIVE_BLOCK_COUNT | 37个原P0定义族 |
| PARAMETERIZED_CASE_COMPLETENESS | 3/3；必要数值缺失0 |
| PARAMETERIZED_PARAMETER_TRACEABILITY | {g['numeric_leaves']}/{g['numeric_leaves']}数值叶 |
| PARAMETERIZED_PHYSICAL_VALIDITY | 三候选静态PASS |
| LITERATURE_PARAMETER_REVIEW_COUNT | 5个可访问全文参数方法审查；另外5篇主文BLOCK |
| DESIGN_PARAMETER_COUNT | {g['design_numeric_leaves']}个赋值叶 |
| DERIVED_PARAMETER_COUNT | {g['derived_numeric_leaves']}个赋值叶 |
| UNRESOLVED_PARAMETER_COUNT | A有14个未闭合BTO赋值主题，与原37族重叠；B缺失0，不相加冒充唯一总数 |
| AUTOMOTIVE_CASE_READINESS | 结构与源清单可用；真实BTO数值实例BLOCK |
| MECHANISM_CASE_READINESS | 静态候选可审查；正式方案未冻结 |
| HISTORICAL_FILES_UNCHANGED | true，20884历史文件哈希一致 |
| FROZEN_BTO_CORE_UNCHANGED | true，13核心文件及数学规范一致 |
| NEW_GUROBI_INITIALIZATIONS | 0 |
| NEW_OPTIMIZE_CALLS | 0 |
| ML_FITS | 0 |
| EXECUTION_AUTHORIZED | false |

P0的39项清单全部保持原哈希；未更改PR #23或其分类/原创性结果。原始汽车工作簿未改。无221次历史结果、35例冻结答案、213次协议修改；没有Fixed-use正式接口或正式实验。

最终八项回答：

1. 可直接使用的来源数据：原12表及其28000笔订单、49种非VIN物料、12节点、11弧、能力/提前期、365产品计划/20组计划、82初始库存和117历史流。它们是公开半实证来源，BTO映射和物理单位按表限定。
2. 仍缺：VIN释放、独立准备资源/窗口、共同物理仓容、匿名SKU经济费用、预算及S/P/D风险时序；计划数据存在，但完整BTO映射仍待复核。
3. 本次没有直接照搬文献数值到B配置；五份全文用于参数构造方法。POM21的mu=1不是本研究需求2的来源。
4. 数学推导：原到货日和相对时间、候选预算B/B_ref、递归BOM原子、有限状态界及抽象仓容。
5. 工程/研究设计：三个合成BOM、输入配额、需求、增量费用比例、时间/能力、KIT及风险日历；每值保留E/D身份。
6. 三个B实例全部赋值；A完整清单保留NULL，不能伪装为数值齐全的可求解实例。
7. A支持真实业务衍生网络的结构适配；B支持在声明假设下检验机制。均不能据此报告企业收益或重新认定T1/T3原创性。
8. B已完成静态候选准备，但尚无联合P0/来源审查及执行授权；两个案例都不自动准入正式或下一阶段有限求解。

证据：evidence/validation_summary.json、static_case_checks.csv、negative_validation_tests.csv、protective_schedule_certificates.json、risk_integer_aliases.csv及来源/数值清单。环境Python {platform.python_version()}；除pyxlsb读取原件和只读冻结schema外，无求解器依赖。压缩快照只保证内容来源，不以gzip时间戳宣称重跑字节相同；重跑后需重建清单。
''',encoding='utf-8')

(OUT/'delivery_index.md').write_text('''# 双案例参数建设交付索引

先读 [静态验收与八项回答](parameter_validation_report.md)、[机器准入门槛](case_readiness_gate.json)。

| 指定交付 | 用途 |
|---|---|
| dual_case_research_design.md | 两案例研究问题、比较方案、声明边界 |
| automotive_data_inventory.csv | 原件12表、字段、身份与许可 |
| automotive_parameter_evidence.csv | A的14个主题来源与适用性证据 |
| automotive_unresolved_parameters.csv | NULL与CONDITIONAL映射缺口 |
| parameterized_bom_evidence.csv | B所有数值叶的逐指针来源 |
| parameterized_bom_derivation.csv | 依设计输入计算的D项 |
| literature_parameter_extraction.csv | 5份全文方法审查与5篇BLOCK |
| economic_parameter_design.md | 增量费用及预算核算 |
| risk_parameter_design.md | S/P/D日历及整数别名 |
| parameterized_case_dual_product.json | 双产品单位BOM完整候选 |
| parameterized_case_multilevel.json | 双产品多层非单位BOM完整候选 |
| parameterized_case_three_product.json | 三产品共享组件完整候选 |
| automotive_candidate_manifest.json | A原始数据快照与显式NULL清单 |
| parameter_validation_report.md | 静态验证、全部验收字段及八项回答 |
| case_readiness_gate.json | 合并P0后的候选与执行状态 |
| delivery_index.md | 本索引 |
| sha256_manifest.csv | 交付文件SHA256，清单自身除外 |

补充：data_version_and_source_resolution.md区分28000订单、294/2058能力与论文70/490示例；parameter_dictionary.md给出物理单位、设计依据与敏感性；candidate_parameter_grid.json为未观察求解结果时建立的候选网格；automotive_design_options.json将设计选项和真实缺口分开。

evidence保存完整原始12表快照（CC BY4.0署名）、114族原P0登记、逐笔历史推导、能力原行定位、14项搜索记录、所有数值检查、给定日程证书及风险别名。原件不在Git内重写；本目录快照独立保存。

复现顺序，均无求解器：

1. `python -B docs/b1_r_dual_case_parameterization/intake.py`（需pyxlsb及原XLSB；脚本核对固定SHA）。
2. `python -B docs/b1_r_dual_case_parameterization/generate.py`。
3. `python -B docs/b1_r_dual_case_parameterization/evidence_register.py`（需所登记本地论文缓存以复核SHA）。
4. `python -B docs/b1_r_dual_case_parameterization/validate.py`（含原本地历史清单保护）。
5. `python -B docs/b1_r_dual_case_parameterization/finalize.py`。
6. `python -B docs/b1_r_dual_case_parameterization/verify_delivery.py`（只读交付与内容哈希检查）。

独立分支codex/b1-r-dual-case-parameterization-20261206，基于P0提交70691e290ba75e713c73567899843f57d62a65b4。仅本目录新增文件；没有P0或冻结核心修改。最终创建独立Draft PR等待人工审阅，不合并。原P0优先权缺口保留，当前EXECUTION_AUTHORIZED=false。
''',encoding='utf-8')
files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='sha256_manifest.csv' and '__pycache__' not in p.parts)
table('sha256_manifest.csv',[dict(path=str(p.relative_to(ROOT)).replace('\\','/'),sha256=sha(p),bytes=p.stat().st_size) for p in files])
print('Built candidate readiness and manifest:',len(files),'files; formal execution authorized=False')

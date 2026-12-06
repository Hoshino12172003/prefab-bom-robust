# 参数静态验证与验收

3/3机制候选完整赋值，通过冻结schema及独立物料原子守恒、PRE可达性、BTO订单时序、资源配额、共享仓容、单位和预算检查。24个故意错误配置全部拒绝。给定保护日程在所有已声明情景的资源日历下合法；它们不是求出的最优结果，也不是正式实验。

参数逐JSON指针核对7813项数值叶，覆盖全部配置数值；其中E设计7696项、D推导117项。重复情景日历中的相同数值按赋值位置计数，不表示这么多个独立假设。D的上游假设仍为设计，PASS_DERIVATION不表示企业观测。

| 验收字段 | 结果 |
|---|---|
| AUTOMOTIVE_SOURCE_COVERAGE | 12/12表；原114族中42 PASS_SOURCE、3 PASS_DERIVATION、32 CONDITIONAL、37 BLOCK |
| AUTOMOTIVE_REAL_PARAMETER_COVERAGE | NULL，缺合格校准分母，不能以42/114冒充 |
| AUTOMOTIVE_BLOCK_COUNT | 37个原P0定义族 |
| PARAMETERIZED_CASE_COMPLETENESS | 3/3；必要数值缺失0 |
| PARAMETERIZED_PARAMETER_TRACEABILITY | 7813/7813数值叶 |
| PARAMETERIZED_PHYSICAL_VALIDITY | 三候选静态PASS |
| LITERATURE_PARAMETER_REVIEW_COUNT | 5个可访问全文参数方法审查；另外5篇主文BLOCK |
| DESIGN_PARAMETER_COUNT | 7696个赋值叶 |
| DERIVED_PARAMETER_COUNT | 117个赋值叶 |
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

证据：evidence/validation_summary.json、static_case_checks.csv、negative_validation_tests.csv、protective_schedule_certificates.json、risk_integer_aliases.csv及来源/数值清单。环境Python 3.12.7；除pyxlsb读取原件和只读冻结schema外，无求解器依赖。压缩快照只保证内容来源，不以gzip时间戳宣称重跑字节相同；重跑后需重建清单。

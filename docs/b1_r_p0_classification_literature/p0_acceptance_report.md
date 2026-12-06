# P0验收报告

基准PR #22：396e45a94188b3a10954333ec7ae895b4e121810。所有修改在独立分支，未覆盖双案例目录。交付完成，但全文缺口与正式实验门槛保持BLOCK。

| 验收项 | 结果 |
|---|---|
| CORRECTED_MIXED_ADVANTAGE_COUNT | 4；严格最坏服务优势，旧表7 |
| EQUAL_SERVICE_COST_ADVANTAGE_COUNT | 8；相同服务时费用更低 |
| STRICT_LEXICOGRAPHIC_ADVANTAGE_COUNT | 12；服务优先、费用次之 |
| T12_PROOF_STATUS | VERIFIED_UNCHANGED_CONDITIONAL_PROOF |
| FULLTEXT_REVIEW_COUNT | 2/7：MA02、FORD15；其余5篇BLOCK |
| T1_NOVELTY_STATUS | 精确T1.2优先权NOVELTY_UNKNOWN；一般灵活性已知 |
| T3_NOVELTY_STATUS | DIRECT_COROLLARY，不作为独立原创理论 |
| INTEGRATED_THEORY_NOVELTY_STATUS | NOVELTY_UNKNOWN；一般综合理论未建立 |
| RETAINED_CONTRIBUTIONS | 条件性S-T1.2、S-I1两实例见证、正确分类及完整证书 |
| DOWNGRADED_CONTRIBUTIONS | S-T1.1/3、S-T3.1/2为支持性结论；S-I1为应用例证 |
| REJECTED_CONTRIBUTIONS | 共享灵活性首次发现；风险翻转必然导致最优位置迁移；一般BOM综合原创理论已建立 |
| NEXT_STAGE_READINESS | BLOCK正式方案冻结与正式实验；允许候选参数整理，须与双案例来源审查合并复核 |
| HISTORICAL_FILES_UNCHANGED | true，20884文件零不匹配；涵盖历史结果保护 |
| FROZEN_BTO_CORE_UNCHANGED | true，13核心文件和模型规范均一致 |
| NEW_GUROBI_INITIALIZATIONS | 0 |
| NEW_OPTIMIZE_CALLS | 0 |
| ML_FITS | 0 |
| EXECUTION_AUTHORIZED | false（正式实验）；P0有限枚举/测试已获授权并完成 |

51种端点政策、B5下29种、25组F/J、原完整1728组参数情境与22608个可行政策情境均重新计算。逐形态服务与最低费用、全部并列最优政策及零增益组合均保留。S-T1.2有27440项费用与14400项运输/齐套独立核验；12项单元测试通过。

原CE1–CE8原样保留，新增CE9。g=0且上下游有专用库存归纯专用，避免把位置混合当成形态混合。原7个严格服务优势中，F=1/J=2、3、4的3项被纠正为服务并列，但混合仍有费用优势。

历史221次结果、35例答案和原213次协议没有执行或修改；Git差异仅限本目录及指定理论文件的修复和清单更新，另给这两个目录添加字节保留属性以保护SHA256跨平台一致性。PR #22原始Git对象未变。不开发Fixed-use正式接口，不启动正式实验，不合并。

机器可读交接以p0_readiness_gate.json为准。允许并行任务继承正确分类、受限理论及候选参数状态；不能继承“原创性已确认”或“正式实验已准入”的判断。全文未取得不是不存在先行结果的证据。

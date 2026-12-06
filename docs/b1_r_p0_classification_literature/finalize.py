"""Build acceptance records and refresh only the explicitly changed manifest rows."""
import csv,hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from recompute import OUT,ROOT,PRIOR,dump,write_csv
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

summary=json.loads((OUT/'evidence/computation_summary.json').read_text())
execution=json.loads((OUT/'evidence/execution_guard.json').read_text())
protection=json.loads((OUT/'evidence/protection.json').read_text(encoding='utf-8'))
review=rows(OUT/'competitor_fulltext_review.csv')
assert execution['passed'] and protection['passed']
gate=dict(
 task='B1-R P0 classification and literature',date='2026-12-06',
 base_HEAD='396e45a94188b3a10954333ec7ae895b4e121810',
 branch='codex/b1-r-p0-classification-literature-20261206',
 P0_DELIVERY_STATUS='COMPLETED_WITH_DOCUMENTED_FULLTEXT_BLOCKS',
 CLASSIFICATION_STATUS='PASS_DISJOINT_EXHAUSTIVE',
 CORRECTED_MIXED_ADVANTAGE_COUNT=summary['corrected_mixed_advantage_count'],
 MIXED_ADVANTAGE_METRIC='strict worst-case service gain over all pure forms including cross-location dedicated and zero',
 EQUAL_SERVICE_COST_ADVANTAGE_COUNT=summary['equal_service_cost_advantage_count'],
 STRICT_LEXICOGRAPHIC_ADVANTAGE_COUNT=summary['strict_lexicographic_advantage_count'],
 T12_PROOF_STATUS='VERIFIED_UNCHANGED_CONDITIONAL_PROOF',
 FULLTEXT_REVIEW_COUNT=sum(r['fulltext_status']=='FULLTEXT_REVIEWED' for r in review),
 FULLTEXT_REQUIRED_COUNT=len(review),
 FULLTEXT_BLOCK_IDS=[r['source_id'] for r in review if r['fulltext_status']=='BLOCK'],
 T1_NOVELTY_STATUS='NOVELTY_UNKNOWN_FOR_EXACT_T12; GENERAL_FLEXIBILITY_KNOWN',
 T3_NOVELTY_STATUS='DIRECT_COROLLARY_NOT_STANDALONE_NOVEL',
 INTEGRATED_THEORY_NOVELTY_STATUS='NOVELTY_UNKNOWN_GENERAL_THEORY_NOT_ESTABLISHED',
 RETAINED_CONTRIBUTIONS=['S-T1.2 conditional structural threshold without priority claim','S-I1 two-instance optimal-set witness without general causal claim','corrected classification and complete certificates'],
 DOWNGRADED_CONTRIBUTIONS=['S-T1.1 supporting lemma','S-T1.3 quota corollary','S-T3.1 allocation identity','S-T3.2 common-cut corollary','S-I1 from general structural theorem to illustrative application'],
 REJECTED_CONTRIBUTIONS=['general commonality flexibility as a new discovery','fixed-policy risk reversal necessarily causes optimal-position switch','established novel integrated theory for general BOM'],
 NEXT_STAGE_READINESS='BLOCK_FORMAL_FREEZE_AND_FORMAL_EXECUTION',
 READINESS_BLOCKERS=['Five competitor main texts still unavailable','Exact theorem priority not resolved','Case-specific parameter source admission must be jointly reviewed'],
 CANDIDATE_PARAMETER_WORK_ALLOWED=True,
 FINAL_PARAMETER_ADMISSION_STATUS='PENDING_JOINT_P0_AND_DUAL_CASE_SOURCE_REVIEW',
 DUAL_CASE_CONFIGS_MODIFIED=False,
 THEORY_AND_PARAMETER_HANDOFF=dict(
   classification='USE_CORRECTED_FOUR_FORMS',
   t12='CONDITIONAL_MATH_VALID; CANDIDATES_ONLY; assumptions in t12_revalidation_report.md',
   t3='SUPPORTING_COROLLARIES_ONLY; do not label novelty confirmed',
   i1='TWO_INSTANCE_WITNESS; no risk-reversal causation',
   automotive='NO_EMPIRICAL_COST_OR_RISK_CALIBRATION_INFERRED_BY_THIS_TASK',
   final_freeze='REQUIRES_JOINT_P0_LITERATURE_AND_CASE_PARAMETER_ADMISSION_REVIEW'),
 HISTORICAL_FILES_UNCHANGED=protection['HISTORICAL_FILES_UNCHANGED'],
 FROZEN_BTO_CORE_UNCHANGED=protection['FROZEN_BTO_CORE_UNCHANGED'],
 NEW_GUROBI_INITIALIZATIONS=execution['NEW_GUROBI_INITIALIZATIONS'],
 NEW_OPTIMIZE_CALLS=execution['NEW_OPTIMIZE_CALLS'],ML_FITS=execution['ML_FITS'],
 EXECUTION_AUTHORIZED=False,
 P0_FINITE_AUDIT_AUTHORIZED=True,
 EXECUTION_AUTHORIZED_SCOPE='False refers to formal optimization/ML experiments; authorized finite P0 arithmetic and unit tests completed',
 EXPECTED_PR_STATE='DRAFT_ONLY_NO_MERGE',tests_passed=execution['tests_run'])
dump('p0_readiness_gate.json',gate)

# Only four repaired source/report rows change; all other prior rows remain pinned.
manifest=rows(PRIOR/'sha256_manifest.csv')
changed={str((PRIOR/p).relative_to(ROOT)).replace('\\','/') for p in [
 'research.py','t1_flexibility_commitment_theory.md','theorem_counterexample_register.csv','evidence/mixed_vs_single_complete_boundary.csv']}
assert changed<={r['path'] for r in manifest}
for r in manifest:
    if r['path'] in changed:r.update(sha256=sha(ROOT/r['path']),bytes=(ROOT/r['path']).stat().st_size)
write_csv(PRIOR/'sha256_manifest.csv',manifest)

(OUT/'p0_acceptance_report.md').write_text('''# P0验收报告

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
''',encoding='utf-8')

(OUT/'delivery_index.md').write_text('''# P0交付索引

先读 [验收报告](p0_acceptance_report.md) 和 [机器门槛](p0_readiness_gate.json)。

| 文件 | 用途 |
|---|---|
| corrected_inventory_classification.md | 四类互斥完整、旧遗漏与口径 |
| corrected_mixed_vs_single_results.csv | 25组逐形态服务/成本和所有并列最优 |
| classification_tests_report.md | 12项回归测试及运行保护 |
| t12_revalidation_report.md | 原证明不变与条件化阈值核验 |
| competitor_fulltext_review.csv | 7篇逐字段审查；2全文、5 BLOCK |
| competitor_theorem_comparison.csv | 6项结论×7篇竞争者，共42行 |
| literature_access_evidence.md | 全文身份、合法渠道与失败证据 |
| revised_novelty_audit.csv | 各数学结果分类与原创性边界 |
| revised_contribution_boundary.csv | 保留、降级、拒绝及候选准入 |
| theory_contribution_assessment.md | 六项原创性问题的明确回答 |
| p0_acceptance_report.md | 全部最终验收字段 |
| p0_readiness_gate.json | 给双案例任务继承的理论与参数状态 |
| sha256_manifest.csv | 本目录、五个修复文件及限定目录字节属性的SHA256；清单本身除外 |

证据目录evidence：完整51政策、25组全部可行政策、原全域政策情境压缩表、全域分类数量、旧遗漏政策、阈值检查、单元测试输出、执行保护和历史/核心哈希保护。所有反例保留在原theorem_counterexample_register.csv，追加CE9。

复现：

1. `python -B docs/b1_r_p0_classification_literature/guarded_validation.py`：重算及单元测试，无优化器。
2. `python -B docs/b1_r_p0_classification_literature/protect.py`：只读原本地历史缓存的哈希保护；路径与原历史清单一致。
3. `python -B docs/b1_r_p0_classification_literature/build_review_tables.py`：序列化本轮人工技术审查记录，不自动推断论文内容。
4. `python -B docs/b1_r_p0_classification_literature/finalize.py`：更新验收及清单；不触碰参数配置。
5. `python -B docs/b1_r_p0_classification_literature/verify_delivery.py`：只读检查交付与清单。

SHA清单不包含自身，避免自引用。复算会更新生成证据，之后应重新执行finalize再核验。历史保护依赖原本地历史缓存，不能在没有该缓存的机器上宣称完成20884项保护复核。竞争网页全文未保存本地PDF，不虚构源PDF哈希或重分发受限全文。

提交目标为基于PR #22分支的新Draft PR #23；实际创建状态及提交SHA以最终交付消息和GitHub为准。禁止自动合并。
''',encoding='utf-8')

files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='sha256_manifest.csv' and '__pycache__' not in p.parts)
files += [ROOT/p for p in sorted(changed|{'.gitattributes','docs/b1_r_structural_theory_development/sha256_manifest.csv'})]
write_csv(OUT/'sha256_manifest.csv',[dict(path=str(p.relative_to(ROOT)).replace('\\','/'),sha256=sha(p),bytes=p.stat().st_size) for p in files])
print(json.dumps({k:gate[k] for k in ['CORRECTED_MIXED_ADVANTAGE_COUNT','FULLTEXT_REVIEW_COUNT','NEXT_STAGE_READINESS','tests_passed']},indent=2))

# P0交付索引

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

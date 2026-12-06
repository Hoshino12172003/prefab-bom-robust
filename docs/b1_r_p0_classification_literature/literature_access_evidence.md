# 竞争全文访问证据与缺口

访问日：2026-12-06。优先使用出版商、机构库和作者公开材料。未使用付费绕过、登录绕过或向作者发送消息。`evidence/direct_download_access_log.json`保留本轮直接HTTP请求的原始结果；随后发现的作者网页全文另记在 `evidence/fulltext_access_observations.json`，不能把早先PDF下载失败误报成后来网页全文也不可读。

**FULLTEXT_REVIEW_COUNT=2/7**：MA02、FORD15。计数指已取得完整主文并完成本任务所需技术段审查；不声称逐页视觉校对。两篇通过作者公开页面读到全文，包括正文、公式/算法及参考文献，并以题名、作者、DOI、期刊页码核对身份。没有取得本地PDF，因此本地PDF SHA256记为不存在，不能伪造。复杂数学字形的网页提取有限，使用具体公式/表格定位和数学结构对比，不照抄损坏公式。

| 文献 | 合法渠道与实际结果 | 主文状态 |
|---|---|---|
| Ma 2002 | [出版商](https://www.sciencedirect.com/science/article/pii/S0377221701003149)预览、PDF直接请求403；后从[Liming Liu作者公开全文](https://www.researchgate.net/publication/223343743_Commonality_and_postponement_in_multistage_assembly_systems)读取pp523–538，作者上传日2019-01-08 | FULLTEXT_REVIEWED |
| DeCroix 2013 | [出版商](https://pubsonline.informs.org/doi/abs/10.1287/mnsc.1120.1660)仅摘要，PDF403；[DBLP记录](https://dblp.org/rec/journals/mansci/DeCroix13.html)显示closed；检索未取得作者/机构主文 | BLOCK |
| Sawik 2021 | [出版商](https://www.sciencedirect.com/science/article/pii/S0305048319306723)片段、PDF403；[AGH机构记录](https://badap.agh.edu.pl/publikacja/132845)无开放全文；[作者文献页](https://www.researchgate.net/publication/340970209_On_the_Risk-Averse_Selection_of_Resilient_Multi-Tier_Supply_Portfolio)明确No full-text available | BLOCK |
| Simchi-Levi 2015 | [MIT机构记录](https://dspace.mit.edu/entities/publication/d44ef29a-78b6-4ec5-a537-d6e4c4f3f55a)列作者终稿main-20150402.pdf，但下载429；后从[Yehua Wei作者公开全文](https://www.researchgate.net/publication/283274831_Identifying_Risks_and_Mitigating_Disruptions_in_the_Automotive_Supply_Chain)读取出版版pp375–390，含Appendix A/B，上传日2015-12-09 | FULLTEXT_REVIEWED |
| Sanci 2022 | [开放出版商主文链接](https://www.tandfonline.com/doi/full/10.1080/00207543.2021.1975058)直接HTML/PDF403，网页工具打开失败；[Bath机构记录](https://researchportal.bath.ac.uk/en/publications/mitigation-strategies-against-supply-disruption-risk-a-case-study/)只链接出版商；[作者文献页](https://www.researchgate.net/publication/354818666_Mitigation_strategies_against_supply_disruption_risk_a_case_study_at_the_Ford_Motor_Company)无全文。可见检索片段和[官方完整在线附录](https://api.figshare.com/v2/articles/16670974)，均不冒充主文 | BLOCK |
| Duc等2024 | [出版商预览](https://www.sciencedirect.com/science/article/pii/S0360835224002912)；[SSRN作者稿记录4516180](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4516180)列40页，PDF请求403。记录不是已读稿件 | BLOCK |
| Jaoui等2026 | [出版商](https://www.sciencedirect.com/science/article/pii/S0377221725007258)仅预览，PDF403；作者/机构/HAL检索未取得主文；在线2025与卷期2026按不同日期处理 | BLOCK |

五篇BLOCK的模型变量、定理、参数数值和实验设置在CSV中逐字段记UNKNOWN。不用摘要断言“论文没有某阈值”，不从公开片段补出未见公式编号。42行理论—论文交叉比较含全部7篇，不忽略访问失败的竞争者。

补充既有全文只用于已知机制边界，**不计入这7篇的完成数**：

- [COMMON04作者PDF](https://www.kellogg.northwestern.edu/faculty/vanmieghem/htm/pubs/VanMieghem2004_MS_Commonality.pdf)：本地已有PDF SHA256 `21411f59b07c37f326c700d02d6f394b8eb8d75cd222b7bbadc0c2f75108d245`；本轮复读pp421–423，Property1/Corollary1及Properties2/4/6。该文已将共用与专用投入的库存/分配问题联系到柔性能力，故一般灵活性价值不能当作首次发现。
- POM21，DOI [10.1111/poms.13286](https://doi.org/10.1111/poms.13286)：本地已有作者稿45页，SHA256 `bf090d545222aeea7c1d5040b1bb409d1548e657bbc2dbc76f331e48b5be5560`；本轮复核PDF9 Table1、PDF17 Eq(9)–(12)、PDF26/27 Theorems3/4（印刷稿内页25/26）。串行系统的库存与备用能力替代/互补已经研究；不能将该串行条件直接套用到本星型整数阈值。

上述本地缓存只读，不重新分发受限PDF。论文检索尚有缺口，因此本审查不出具完整优先权排除证明。补齐五篇主文、逐式比较并结合案例参数来源后才能复核下一阶段准入。

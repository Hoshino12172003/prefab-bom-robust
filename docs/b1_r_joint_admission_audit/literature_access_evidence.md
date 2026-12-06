# 五篇竞争主文继续获取的证据

日期：2026-12-06。使用普通公开HTTP请求、出版商网页、作者/机构记录、公开作者稿及OpenAlex位置索引，无登录绕过、付费绕过或向他人发信。`evidence/http_access.json`记录20个独立URL的状态、最终URL、类型和响应SHA。HTTP200或OpenAlex标为OA均不等于已取得主文：必须核对实际PDF签名/正文身份。`evidence/literature_search_log.csv`保存逐篇检索链；不声称穷尽全网。

| 主文 | 实际检索与访问 | 具体全文定位/结论 |
|---|---|---|
| DECROIX13 DOI10.1287/mnsc.1120.1660 | 出版商PDF403；网页工具PDF请求转摘要。[Wisconsin作者页](https://business.wisc.edu/directory/profile/greg-decroix/)可见论文题名，但未取得主文。OpenAlex仅出版商位置、closed、无机构全文。题名/DOI+author manuscript/pdf检索未找到可读主文 | BLOCK；公式、定理、实验页码UNKNOWN，不从摘要补写 |
| SAWIK21 DOI10.1016/j.omega.2020.102267 | 出版商PDF403；[AGH机构页](https://badap.agh.edu.pl/publikacja/132845)无开放全文；[作者文献页](https://www.researchgate.net/publication/340970209_On_the_Risk-Averse_Selection_of_Resilient_Multi-Tier_Supply_Portfolio)明确No full-text available；OpenAlex closed | BLOCK；不能把同作者其他年份论文或书章当作该主文 |
| SANCI22 DOI10.1080/00207543.2021.1975058 | 出版商HTML/PDF403或网页工具不可访问；[Bath机构页](https://researchportal.bath.ac.uk/en/publications/mitigation-strategies-against-supply-disruption-risk-a-case-study/)标CC许可但只链接出版商；[作者文献页](https://www.researchgate.net/publication/354818666_Mitigation_strategies_against_supply_disruption_risk_a_case_study_at_the_Ford_Motor_Company)显示无全文。OpenAlex将figshare16670974列OA，PR23已确认那是附录。Michigan博士论文返回200但实际是1910字节HTML，不是PDF；即使取得论文也不能自动替代这篇已发表主文 | BLOCK；摘要/搜索可见公式片段、附录、博士论文章节均不计完成 |
| DUC24 DOI10.1016/j.cie.2024.110170 | 出版商PDF403；[作者SSRN4516180](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4516180)公开记录40页；广告中的具体Delivery URL403。OpenAlex green仍指同一SSRN记录，没有可读取的PDF | BLOCK；记录页、40页元数据和摘要不能计全文阅读 |
| JAOUI26 DOI10.1016/j.ejor.2025.09.008 | 出版商PDF403；DOI/题名+author manuscript/repository/HAL检索未取得主文。DBLP XML请求202，响应是非论文HTML而非可用稿件；OpenAlex closed且无仓储全文 | BLOCK；在线2025/卷期2026分别记录，不据日期差异推断内容 |

`new_complete_main_text_reviews_among_five=0`。五篇全部保留BLOCK，PR23的2/7完成数不提高。确切阈值优先权仍UNKNOWN。新增公共预算文献Guo23不是这五篇之一，不能拿它冲抵竞争全文缺口。

## 补充来源及精确定位

Q21（用户本地完整PDF）重新读取pp147-149、154-155，重点Eq2/4/5/17、§4.7/Table8；文件SHA继承PR24并独立核对。涉及原表全部12页签的每行每列重新对比，见静态证据。

MA02、FORD15、COMMON04、POM21的具体全文定位和差异继承PR23的登记，不冒称本轮新取得。尤其T1.2近似文献关系见 `t12_conditions_revalidation.md`，五篇BLOCK差异始终保留UNKNOWN。

Guo23旧作者PDF链接404，沿[当前作者主页](https://guo.ph/)的PREPRINT链接合法取得[当前作者稿](https://guo.ph/pub/ejor23.pdf)，SHA256 `08d2cf2b34528ed0f572f33e25d12abfc6cf998422274ab0d65706eb05cb794e`。41页，2023-07-05；本轮完整阅读与公共预算判断有关的§3.1-3.5，重点PDF8 Fig2、PDF9 Eq1.1-1.11、PDF11-13§3.4/3.5，不宣称完成其算法全部证明审查。该稿缺明确再分发许可，因此保存在本机独立缓存、仅提交阅读笔记和源哈希，不在仓库重发全文。

2023中央储备办法9页可提取文本；2026中央救灾资金办法8页为扫描图，文本提取为空，本轮逐页视觉审阅，PDF页码和印刷页码单独区分。公共法规原件及哈希保存在本任务独立目录，未向汽车或合成配置迁移任何政策数值。

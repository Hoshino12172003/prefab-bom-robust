# 核心文献：取得状态、逐命题差异与UNKNOWN

阅读轴：reviewer-assessment；全文与受限片段分别标记；general/algorithmic；equations、related-work、limitations；deep。事实以原文/作者稿为界，不以访问失败证明创新。

## 本轮取得的新证据

1. [Lücker–Chopra–Seifert，POM 2021](https://doi.org/10.1111/poms.13286)：已取得[City正式仓库作者稿](https://openaccess.city.ac.uk/id/eprint/25072/1/Mitigating_product_shortages_vf_with_authors.pdf)，仓库封面标accepted version，正文日期May 9, 2020；期刊最终版差异未核验。PDF SHA为`bf090d545222aeea7c1d5040b1bb409d1548e657bbc2dbc76f331e48b5be5560`。读取§3、§4、§6与附录A.7/A.8相关证明；视觉核验PDF40–41页。
2. [Lefebvre–Schmidt–Thürauf，MPC 2026](https://doi.org/10.1007/s12532-025-00300-3)：已取得出版社全文PDF，SHA为`b1a8a8c1aaf9eba8e3923fa32cdc336d13069239fdee3c7377e5adfcff419957`。读取假设1–6、§3、§4.1定理1/证明、§4.2定价相关段；视觉核验PDF5、10页。没有声称本轮逐页审完所有计算实验和算法附录。

Ford主文、C&IE2024期刊主文、EJOR2026主文PDF请求仍403。SSRN的C&IE前稿只取得摘要/页面信息，不能升级为40页主文已读。获取尝试保存在`sources/fulltext_access_attempts.json`和`additional_access_attempts.json`；失败页面不存作PDF。原B1来源缓存及其旧状态不回写，以便保留证据增量。

## POM：T1/T3最接近的库存—产能先行命题

作者稿§3/A.1–A.8为串联转换、确定需求、零供给提前期、无限正常产能、有限备用产能，至多一个阶段同时中断；目标为长期平均期望费用。式19/23的最优性关系用于附录A.7/A.8，定理3讨论同阶段梯级RMI与备用产能替代，定理4讨论上游RMI与相邻下游备用产能互补。

T1的整数目标服务、事前形成配额和预算区域不是该文的同一问题；但**库存与产能互补、下游库存防护价值已被覆盖**。不能将本轮P1闭式直接称首创。T3的共同组件/专用用途锁定及第三BOM配套遮蔽不同于该文串联结构；其它文献是否已有完全相同命题仍UNKNOWN。该稿不提供本文T2多产品共享组件奇环强化的排他性证据。

## MPC：为什么不能直接套强化凸包式

其假设5规定第一阶段与追索仅通过二元禁止型链接进入：$Y(x,\xi)=Z(\xi)\cap\{0\le y_i\le u_i(1-x_i)\}$；定理1利用该结构将追索凸包闭包表示为场景极点/极射线组合。它已覆盖“整数追索+强化Master+列生成+CCG”的方法主线，B1不能靠换名称宣称新算法。

B1库存数量右端不是直接的二元禁止型。最小反例：$Z=\{q\in\{0,1\}\}$，库存$X=1$、每批需2，真实$\operatorname{conv}\{q:2q\le1\}=\{0\}$；先取$\operatorname{conv}Z=[0,1]$再与$2q\le1$相交却包含$1/2$。所以该凸包交换不能直接推广。它不证明所有编码/重构都无法落入该文框架；可重构性及代价仍需研究，创新性UNKNOWN。

## 仍缺主文的三项：不越界比较

| 文献 | 现有可核验材料 | 对T1/T2/T3可说什么 | 不可声称什么 |
|---|---|---|---|
| [Ford Sanci等2022](https://doi.org/10.1080/00207543.2021.1975058) | 出版社片段、原目录完整官方在线附录 | 备份库存、产能、采购及响应期的联合缓解已有研究 | 不宣称完整主模型/全部命题已核验，T1/T3是否完全等价UNKNOWN |
| [C&IE Duc等2024](https://doi.org/10.1016/j.cie.2024.110170) | publisher preview、[SSRN前稿页面](https://doi.org/10.2139/ssrn.4516180) | 多产品共享组件、网络与库存定位并非新颖本身 | 不宣称其不含某聚合/强化命题；T1–T3公式级对照UNKNOWN |
| [EJOR Jaoui等2026](https://doi.org/10.1016/j.ejor.2025.09.008) | 出版社范围/方法预览 | BOM、供给/生产/运输不确定性、库存及PBD已结合 | 第二阶段整数域、确切割与证明仍UNKNOWN，不能作排他性结论 |

## T2经典来源与原创限制

[Chvátal 1973](https://doi.org/10.1016/0012-365X(73)90167-2)、[Wolsey 1975](https://doi.org/10.1007/BF01580441)是整数取整/0–1面与cover的经典先行研究。仅核验原发布信息及本轮自含证明，不声称已全文逐式复读。势界是守恒/LP对偶，单商品投影是最大流最小割。严格LP改善是真实的，但不能作为“新BOM割族”原创证据。

机器可读的逐命题矩阵见`literature_proposition_comparison.csv`：每核心来源分别对应T1、T2、T3，明确已知内容、差异、未知与访问级别。数学PROVED与NOVELTY_UNKNOWN可以同时成立；FULLTEXT_ACQUIRED不等于ALL_PROPOSITIONS_REVIEWED。

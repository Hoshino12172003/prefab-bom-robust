# 仓库已完成成果公开留档

先核查默认分支及全部已获取远端分支，再上传缺失的完成成果。没有把“尚未合并”当作“尚未上传”。既有#14→#15→#16保留，Scenario扩展另起PR；其余按Legacy→B0→B1→本轮审计建立审阅链。所有PR均不自动合并。

- [Archive B0 parametric models, evidence research and mechanism pilots](https://github.com/Hoshino12172003/prefab-bom-robust/pull/19)（Draft，未合并）
- [Archive B1 architecture, refined BTO prototype and exact certification](https://github.com/Hoshino12172003/prefab-bom-robust/pull/20)（Draft，未合并）
- [Archive outstanding audit and Oracle execution-support records](https://github.com/Hoshino12172003/prefab-bom-robust/pull/17)（Draft，未合并）
- [Archive Scenario Agent V1.1 diagnostics and Oracle pilot evidence](https://github.com/Hoshino12172003/prefab-bom-robust/pull/18)（Draft，未合并）

当前PR还包含B1-R第二轮22项主交付及完整验证证据。参数、文献、理论三条准入分别报告；真实案例P0仍NO_GO，不因归档而升级。原工作区HEAD及7个既有跟踪修改不变。

源码和主要报告按原路径直接审阅。大型solver日志、MPS、checkpoint、证书及失败记录按原相对路径存入ZIP。B0因大对象网络失败使用8MiB传输片，25个ZIP共133片，分片与重组SHA全部验证。核验/重组命令（从本PR完整checkout执行）：

```powershell
python -B docs/repository_archive_20261205/assemble_b0_archive.py
python -B docs/repository_archive_20261205/assemble_b0_archive.py --output-directory D:/b0_public_archive_restored_20261205
```

第二个命令要求新目录，拒绝覆盖；先按transport_parts.csv顺序核对分片和完整ZIP，再按各模块file_manifest.csv核对条目。不会执行归档的研究脚本。

complete_artifact_coverage.csv.gz覆盖原快照30,498项：已在远端、已公开脱敏/换行/LFS变体、已新增归档或明确排除。没有未知漏项。3个旧根元数据文件另存快照，不覆盖远端更完整的README/配置。分支和本地/公开完整commit SHA分别登记；API发布commit与本地commit可能不同，但已核对树完全相同。不能将源工作区未提交成果冒称旧冻结提交。

沿用docs/public_release.md：原始XLSB及私有输入、第三方论文全文/提取缓存、许可证不公开；保留来源URL与哈希。临时测试树、重复clean-export、运行缓存留本地并明确排除。公开副本只做路径/许可证信息脱敏或第三方内容过滤，原始文件与冻结SHA均不变；原冻结字节门可能拒绝公开副本，需用公开清单而不是改原证书。论文缺口与UNKNOWN/CONDITIONAL判定完整保留。

本轮新增Gurobi初始化0、optimize0、ML fits0。归档不等于重新认证、求解授权、真实案例校准或原创性通过。

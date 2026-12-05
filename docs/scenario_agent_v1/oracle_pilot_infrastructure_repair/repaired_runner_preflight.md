# 修复后的独立runner验收

状态：READY_FOR_EXPLICIT_REAUTHORIZATION。repair_id=oracle-pilot-native-io-repair-27c4f27e7c6bc7ed496966e8433b67001bfc9a1a8125b16b92d6b9e6d6a7877d，科研protocol_id保持oracle-pilot-v11-eef599b1f6e4bdc64cbc001771488552022083c7c1d266cf1d96b71e83b54894。

36项测试全部通过，包含原24项及新增12项；无求解器测试禁止导入gurobipy/sklearn。真实文件探针单独进行了8次Env初始化和8次文件探针，optimize=0、新精确标签=0、ML fits=0。

最小修复：D:/gurobi_pilot_logs/提前创建，run/query/attempt组成唯一ASCII名称，exclusive-create防冲突。OutputFlag=1、LogToConsole=0，Env启动前绑定LogFile。Model/Env关闭后shutil.copyfile归档到每个原仓库attempt目录，源/目标SHA一致后os.remove暂存源。MPS使用同一机制，因为真实probe已证实该接口也受影响。任何复制、SHA或删除失败均抛基础设施错误，保留可用源文件，不能完成认证；不关闭日志规避问题。日志和模型归档receipt也进入结果SHA及精确认证门。

旧runner全文件、旧binding、原始失败checkpoint、授权记录、失败packet与traceback均保留。旧状态目录不可写入新runner；新状态目录为<REPOSITORY_ROOT>\experiments\scenario_agent_v1\oracle_pilot_v11_repaired。91个pending身份不变，首个仍是K215_C/NR。旧失败属于INFRASTRUCTURE_FAILURE_BEFORE_OPTIMIZE；新运行不把它算成额外独立样本。7个历史标签仍按原来源认证复用。

回归覆盖：缺父目录、非ASCII路径拒绝、ASCII归档及删除、名称冲突、copy失败、SHA不一致、归档目标冲突、10013传播及日志保留、旧失败pending恢复、撤权拒绝、前三格授权隔离、归档receipt缺失拒绝认证。原24项保留原测试主体，仅调整synthetic packet helper满足新增归档认证字段；原测试源码已归档，变化列入repair_change_manifest.csv。

Dry-run：98格、7复用、79风险+12 NR=91 pending，重复0、未决0。参数、模型、目标、policy、RHS、评价指标以及既有V1/正式C&CG均未变。149个原证据/数据/模型文件SHA保持不变。当前未创建真实修复执行目录，授权false。

用户最新消息已额外授权首3个正式任务；本修复快照记录的是运行之前的零优化状态。下一阶段只授权这3个query，不能凭此前91次授权直接继续剩余88次；首3结果另存独立审计，不回写本修复验收结论。成功后暂存目录为空，归档失败则保留源证据并BLOCK。

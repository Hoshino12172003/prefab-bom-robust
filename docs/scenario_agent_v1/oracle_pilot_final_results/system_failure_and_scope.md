# 最终系统异常与覆盖范围

执行状态BLOCKED，精确矩阵PARTIAL：61/98（7历史复用+54新增精确），1失败未认证、36未尝试。
本轮授权88格中52格被调度，51格精确认证，1格在optimize之前失败；36格未调度。原有10格未重复求解且checkpoint SHA未变。

K644_T / R3_S25_D7_ABRUPT的os.replace(temp, phase.json)发生WinError 5。traceback下划线定位在写SOLVING的首个atomic，尚未调用model.optimize；旧phase=BUILDING，临时文件内容为SOLVING。原packet的FAILURE_AFTER_OPTIMIZE_ENTRY仅根据optimization_started.json意图文件命名，不代表实际完成优化。本状态目录55个意图文件、实际54次optimize；该格Q/bound/gap/完整primal与残差均NULL。solver log、MPS、matrix和未替换成功的临时文件均保留。未通过重算或日志中的文字冒充精确证书。

较早一次psutil.NoSuchProcess发生在worker正常退出后的RSS采样，其完整packet已通过原认证器验证并按既有恢复机制接收；没有再次调用该格求解器。两个执行区段、原始错误、恢复以及各次授权/撤权均保存。后续WinError 5触发停止，未擅自修改runner、参数或再尝试。

8个完整政策是K215的7种support及K644_C；K644_T和K644的其余5种support不完整。policy_coverage.csv保留14政策的缺失格，excluded_policy_pairs.csv明确保留63个不可比较policy pair，完整目录可比较pair只有28。风险激活可以使用52个具备同policy NR的精确配对，但不能把这些不完整政策用于完整目录rank/regret。

8个完整政策的最坏集合一致，严格翻转0、互斥切换0。冻结Catalog仅K644_C的regret为474 vehicle，其他7个完整政策为0；6个不完整政策的regret均NULL。该单次Catalog推荐错误不能证明configuration-aware Agent有增量，因为目前可比较的真实最坏身份并没有随policy变化。不能用事后最坏身份改写冻结基线，也不能把未比较policy判定为没有翻转。

当前授权已撤销。完整pilot科研结论暂缓，暂不训练ML；是否修复原子写入机制并继续剩余格，须独立处理基础设施和失败attempt。已有全部正负结果保留，不合并PR。正式C&CG、V1及冻结设计未修改。

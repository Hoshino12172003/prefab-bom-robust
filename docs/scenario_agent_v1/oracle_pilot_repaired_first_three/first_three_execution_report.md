# 修复后的前三个Oracle任务验收

**FIRST_THREE_EXECUTION: PASS**；只执行冻结manifest前三格K215_C（305,0,0）：NR、R1_S25_D7_ABRUPT、R1_S75_D7_ABRUPT。全部精确认证，未继续其余88格。

|scenario|Q / bound|gap|exact residual|solver秒|worker墙钟秒|采样峰值RSS MB|
|---|---:|---:|---:|---:|---:|---:|
|NR|26753 / 26753.0|0.0|0|0.862000|10.829|292.086|
|R1_S25_D7_ABRUPT|26516 / 26516.0|0.0|0|0.822000|10.437|294.736|
|R1_S75_D7_ABRUPT|26042 / 26042.0|0.0|0|0.984000|10.937|302.412|

每格75810 general integer变量（无第一阶段重优化）、23019约束；fixed policy、实际应用RHS hash、model instance、objective及全部冻结参数匹配。status=OPTIMAL、ObjVal=ObjBound、MIPGap=0，原始浮点残差在冻结范围内，完整整数向量的全部约束精确残差为0，整数目标与Q一致。checkpoint与原始MPS、稀疏矩阵、primal、solver log均已保存并逐文件复核SHA。

日志和MPS经Model/Env关闭后shutil.copyfile归档、源/目标SHA验证、os.remove删除暂存源；每格都有native_io_archive.json。D:/gurobi_pilot_logs/当前文件数=0。后续相同机制在所有成功归档任务中删除本次暂存源；若归档失败须保留源证据并停止，不能以清空目录代替归档。

修复阶段36项无求解器测试通过；真实文件探针8次Env初始化、8次探针、optimize=0。随后前三个正式任务3次Env初始化、3次optimize，总Env初始化11次。本报告没有将Gurobi调用笼统计为0。

本次执行墙钟35.281秒、累计solver时间2.668000秒，监督采样最大worker RSS为302411776 bytes。3/4 GB为Gurobi环境内存限制；RSS采样不是整个Python进程的绝对峰值内存保证，也不能把本次时间解释为C&CG加速。

完整矩阵仍为98格，当前10格认证（7历史复用+3新增）、88格pending，无新增失败/未认证格。旧K215_C/NR的10013失败attempt、旧授权与旧runner身份链完整保留在旧执行目录及修复archive；本次同query ID恢复不构成额外独立监督样本。原模型、目标、政策、RHS、资源限制、评价指标、V1数据及C&CG均未改变。

当前独立授权已关闭。状态为FIRST_THREE_PASS，等待剩余执行范围的后续指令；不训练模型、不自动继续88格、不合并PR。修复报告的READY_FOR_EXPLICIT_REAUTHORIZATION/optimize=0为修复验收时点快照，本报告单独记录用户随后授权的3次真实优化，二者不可混为同一时点。

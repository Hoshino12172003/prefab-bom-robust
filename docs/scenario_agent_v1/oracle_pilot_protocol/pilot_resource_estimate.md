# 计算资源预算（估计，不执行）

最终14政策×7RHS=98格；复用7，新增风险79、NR 12，合计91次。COMPATIBILITY_BLOCKED复用候选不被接收，其对应格已计入NEW_EXACT_SOLVE，不是免费标签。

PHASE31R历史n=480，solver中位数=0.683s、P90=0.789s、max=1.166s；按91次线性估算分别为1.04/1.20 solver-min。

PHASE32P历史n=756，solver中位数=0.768s、P90=0.862s、max=1.154s；按91次线性估算分别为1.16/1.31 solver-min。

单次180秒、串行单worker、无自动retry，总solver时间上限4.55小时；不含构建、验证、日志和调度。每cell另设60秒构建/证书监控预算，超出保留失败等待审查；阶段墙钟规划上限6.07小时，不承诺一定完成精确认证。历史中位数只能用于预算，不能保证新冲击耗时。

Gurobi SoftMemLimit=3 GB、MemLimit=4 GB（十进制10^9 bytes），仅一个env/模型/worker；进程RSS外部guard为6 GB，启动前要求可用RAM≥8 GB、空闲磁盘≥10 GB。SoftMemLimit为温和退出，hard MemLimit可能抛OUT_OF_MEMORY且无法取得解，因此checkpoint须在solve之前落盘；soft检查间隙可越限，不能当进程RSS硬限制。见[Gurobi参数文档](https://docs.gurobi.com/projects/optimizer/en/13.0/reference/parameters.html#parameter:SoftMemLimit)与[MemLimit](https://docs.gurobi.com/projects/optimizer/en/13.0/reference/parameters.html#parameter:MemLimit)。内存不足暂停，不自动提高限制。

本机本次只读观察约31.5 GiB总RAM、14.9 GiB空闲，非资源预留；执行时须重查。日志/模型/稀疏矩阵/整数见证按每格20 MB规划约2 GB，另留≥8 GB磁盘用于临时文件。硬件不足时不得并行或切换求解器以绕过协议。没有启动Gurobi或测试license。

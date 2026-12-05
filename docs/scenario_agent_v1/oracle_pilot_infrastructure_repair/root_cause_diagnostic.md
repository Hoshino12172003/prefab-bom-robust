# Gurobi 10013 真实根因诊断

结论：CONFIRMED，本机Gurobi 13.0.1的原生文件接口对非ASCII路径字符串产生编码不匹配。不是目录不存在、Python写权限不足或原路径过长。

原LogFile精确字符串：`<REPOSITORY_ROOT>\experiments\scenario_agent_v1\oracle_pilot_v11\attempts\4424db2ac761c747\001-2e32875ba940490f9a25ea3f60961477\solver.log`，长度156字符，父目录存在。原始异常堆栈定位到Model.Params.LogFile，完整模型与optimize之前。

Python对原路径和ASCII路径均exclusive-create、写入、fsync、复制、SHA核对、删除成功，排除本次目录缺失、写权限与已占用文件。真实Gurobi保持OutputFlag=1、LogToConsole=0，Env.start后Model.LogFile原绝对路径复现10013；短ASCII绝对路径通过，同一中文目录的ASCII相对路径通过。

在同一ASCII目录中，同长度58字符的ASCII文件名通过；非ASCII文件名没有在预期名称生成日志，却产生乱码名。实际前缀码点为['0x6d93', '0x74ae']，预期“中”为0x4e2d。系统ACP=936；这是实际文件名变形证据，不能仅凭路径含中文作判断。该乱码日志已枚举识别、复制归档、核对SHA后删除，原始字节保留在probes/E_mangled_actual_filename.log。

设置顺序对照：ASCII LogFile在Env.start前设置也通过；日志没有被关闭。全部8次Env初始化成功，8次文件探针，正式优化次数0。两次export探针仅创建空模型，不构建pilot MILP，不optimize。中文绝对MPS路径同样10013，ASCII导出通过，故修复同时覆盖这一必要的原生文件边界。

所有探针日志关闭后归档，原失败目录恢复到原有状态；D:/gurobi_pilot_logs/当前为空。完整参数、路径、CWD、日志内容、错误和SHA见logfile_probe_results.json及probes目录。本结论仅限实际测试的版本和Windows环境，不推断其他平台行为。

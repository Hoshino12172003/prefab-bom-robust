# 修复后执行命令

已收到的最新授权仅执行冻结manifest前三个新增Oracle；不得自动扩展至其余88次。

```powershell
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' dry-run
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' authorize --confirm-protocol 'oracle-pilot-v11-eef599b1f6e4bdc64cbc001771488552022083c7c1d266cf1d96b71e83b54894' --query-limit 3
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_repaired_pilot_first_three.py'
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' status
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' integrity
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' revoke
```

first-three入口对每个结果完整认证，任一失败立即停止，结束时自动撤权。integrity在只完成前三格时退出3是预期的全矩阵未完成状态。原失败目录只读，不能通过旧默认run/resume绕过scope门。若前三格运行中断，不重复使用first-three入口自动重试；先审计checkpoint及attempt预算。

后续91格全部执行完且归档全部成功时D:/gurobi_pilot_logs/应为空；当前只执行3格也进行同样清空验收。清理仅删除本次创建且已SHA核对归档的暂存源文件，不删除失败证据或他人文件。

# Oracle pilot 本地执行命令（尚未授权）

以下命令在Windows PowerShell执行。入口已在临时状态目录中测试；`authorize`正向测试仅作用于临时mock目录，真实目录没有授权或求解。`run`/`resume`的真实求解分支本阶段未执行。默认读取本仓库冻结协议，默认输出到`<REPOSITORY_ROOT>\experiments\scenario_agent_v1\oracle_pilot_v11`。

1. 无求解器计划复核：
```powershell
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' dry-run
```
2. **仅在用户后续明确批准91次求解及冻结预算后**，显式授权（不会同时启动）：
```powershell
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' authorize --confirm-protocol 'oracle-pilot-v11-eef599b1f6e4bdc64cbc001771488552022083c7c1d266cf1d96b71e83b54894'
```
3. 正式执行（单worker顺序；当前未授权会以退出码2拒绝）：
```powershell
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' run
```
4. 查看状态（可在另一PowerShell窗口执行）：
```powershell
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' status
```
5. Ctrl+C中断后恢复：
```powershell
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' resume
```
恢复只处理从未尝试的格、提升已有完整认证的孤立结果；不会自动重试失败/中断attempt，不会覆盖旧attempt。若需要重试，须先另行确认预算并明确追加授权：
```powershell
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' authorize --confirm-protocol 'oracle-pilot-v11-eef599b1f6e4bdc64cbc001771488552022083c7c1d266cf1d96b71e83b54894' --allow-retry-failed
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' resume
```
6. 结束后完整性审计（退出码0=全98格认证且NR单调性通过；3=未完整或单调性失败，2=身份/文件损坏）：
```powershell
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' integrity
```
7. 撤销授权（追加独立false记录，不改冻结文件）：
```powershell
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' revoke
```
授权与撤销记录在独立执行目录中追加保存，`authorization_current.json`是原子指针。原协议`execution_authorization.json`永远保持false。所有入口重新检查冻结源文件和SHA；runner、测试或已签审查文件变更后拒绝沿用旧验收和授权。不得手改checkpoint或删除失败记录。

可复现无求解器测试：
```powershell
$pilotTestRoot = Join-Path ([System.IO.Path]::GetTempPath()) ('oracle-preflight-' + [guid]::NewGuid().ToString('N'))
& 'C:\Program Files\Python312\python.exe' -m pytest '<REPOSITORY_ROOT>\tests\test_oracle_pilot_preflight.py' -q --basetemp $pilotTestRoot
```
默认pytest临时根在此机器存在访问限制，故使用新建唯一临时路径。无须更改PowerShell执行策略。Python依赖见`<REPOSITORY_ROOT>\requirements_oracle_pilot.txt`。

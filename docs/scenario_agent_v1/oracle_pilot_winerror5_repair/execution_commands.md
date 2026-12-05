# 后续实际执行命令（本阶段未授权、未执行）

```powershell
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' dry-run
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' status
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' authorize --confirm-protocol 'oracle-pilot-v11-eef599b1f6e4bdc64cbc001771488552022083c7c1d266cf1d96b71e83b54894' --pending-only
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' resume
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' integrity
& 'C:\Program Files\Python312\python.exe' '<REPOSITORY_ROOT>\scripts\run_scenario_agent_oracle_pilot.py' revoke
```

只有后续明确授权时才运行authorize/resume。目前不执行。pending-only精确选择37格；61格已认证checkpoint直接跳过，失败格使用新的002 attempt目录，保留原001 attempt和failed_checkpoint_original.json。不增加独立policy–RHS样本，不自动重试数值失败。每个状态/结果原子替换的重试只重复os.replace，不重复model.optimize。任何失败必须保留结果并按冻结机制停止。研究设计和solver参数完全不变。

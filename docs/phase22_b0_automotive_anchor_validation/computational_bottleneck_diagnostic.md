# 计算瓶颈诊断

本轮为限定正确性/接入验证，不是算法性能论文实验。运行时间包含只读Python profiler开销。

原生solver Runtime总和：46.99799919128418秒。

观测函数计时（层级包含关系，不可全部相加）：

```json
{
  "model_build": 434.8454100000672,
  "integer_mapping": 768.3726341999136,
  "native_optimize_wall": 48.616238199174404,
  "stage_raw_export_write": 2299.368206900079,
  "independent_witness": 5608.82993239956,
  "bound_certificate": 0.10274829948320985,
  "stage_certificate_checkpoint_write": 7.47662889957428,
  "stage_inclusive": 16093.668343002442,
  "task_execution_inclusive": 18380.461418900173
}
```

模型构建、整数化、原生optimize、独立物料回放、界认证和两个阶段写入函数有独立观测。原有理矩阵逐行核验、初始输入/最终日志归档和SDK列行导入没有全部单列计时，保留NULL；不得把task inclusive残差都说成求解器内部时间。根节点信息与分支节点数保留原始日志/快照，日志无该字段时不补造。

进程树RSS名义每100ms轮询，实际间隔还包含监测、写入及调度开销，可能漏短峰；Gurobi软1GB/硬2GB只约束其环境，不是Python树总量保证。系统可用RAM启动门8GiB、磁盘2GiB、单worker、单次30秒未修改。TimeLimit约束每次原生优化，不约束模型构建、Python认证和归档的总墙钟。

原始资源样本elapsed字段保存perf_counter绝对读数，不能当作持续秒数。总墙钟采用execution_outcome.wall_seconds，各任务采用对应inclusive计时。

锚点均完成，但不能把微型或少量锚点时间外推完整66+220pilot；完整pilot仍需另行审阅与授权。
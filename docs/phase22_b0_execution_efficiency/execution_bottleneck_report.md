# 执行瓶颈

历史墙钟19768.262秒，原生solver Runtime 46.998秒。独立物理见证观测约5608.830秒、原始阶段写入约2299.368秒，均含全局profiler开销；未计量的余量不能直接归于认证器。原始回放仅NR、三次交替重复，详见replay_summary.csv。

本轮低开销阶段计时汇总：

```json
{
  "protected_hash_verification": 180.81098209973425,
  "case_load_once": 4.287133399862796,
  "task_specification_build": 1.23801209917292,
  "replay_compile": 0.20987930009141564,
  "archive_hash": 1.3655283963307738,
  "integer_mapping": 1.0326546002179384,
  "atomic_metadata_write": 0.44097119849175215,
  "SDK_translation": 0.17435860028490424,
  "native_optimize_wall": 0.4214385007508099,
  "witness_extraction": 0.08689200039952993,
  "exact_matrix": 2.3466604007408023,
  "physical_cost_service": 0.871452100109309,
  "optimality": 0.0012210002169013023,
  "task_inclusive": 14.041032799053937
}
```

覆盖18类工作及NULL项见phase_measurement_coverage.csv。没有关闭全局profiler的55场景端到端对照，不能把NR回放倍数外推完整Pilot，不能将工程优化称为数学算法创新。

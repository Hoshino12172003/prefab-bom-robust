# 汽车案例执行后端规格 v0.1

共享数学规格仍为原`prefab_b0_parametric.direct.build_direct`/`static_a.build_static_a`，共享精确整数化为原`backend.mapping.compile_model`，共享SDK列/行/目标/状态接口为`GurobiSession`方法。本轮不改任何旧文件；独立`prefab_b0_mechanism.execution`提供策略和基础设施。`ScopedSession`复用共享会话方法，但只由新的汽车授权工厂持有独立token构造真实会话；没有调用旧私有授权token或删旧门。

Synthetic策略仍要求原独立有限枚举参考，仍执行完整联合盒；原189项回归保持。Automotive策略不需要伪造微型参考：每阶段先独立物料/时间/成本回放，再检查原有理行、固定层级行和已证明目标格点上的原生最优界。两类策略共享Direct，不改变数学问题适应认证器。

优化任务依原清单执行两级、所需R0/R1和N/P范围。固定评价只maxZ一次，完整PRE严格固定。关键面由独立任务的128全集门控制，不执行常规216³枚举。三个条件任务实现了纯策略API；当前锚点授权配置不允许其或其余完整pilot任务启动。

真实入口`runner.execute_authorized`和CLI均先拒绝FALSE授权，再校验配置、任务、源代码/CLI、网络、风险、完整上下文身份。队列重新核验17,638保护文件并从原11个锚点源记录派生模型，未修改66个优化规格。输出只在独立experiments/b0_mechanism_anchor_runs子目录，授权必须是该新run内的独立记录，禁止改旧docs授权。

拟执行SDK13.0.1、Threads1、Seed0、TimeLimit30、SoftMemLimit1GB、MemLimit2GB、MIPGap/MIPGapAbs0、三容差1e−9全部沿用冻结协议。每次构建前和SDK前均查8GiB可用RAM、2GiB磁盘。无默认并行，一次只构建一个场景展开模型；Python RSS50ms采样，不把Gurobi环境限解释为整个进程硬保证。

本轮真实SDK导入/Env/Model/API/optimize均0。Mock包括会话/原生壳/档案写入，不是汽车案例求解或许可证验收。实际SDK参数兼容性、许可证、数值和资源仍待锚点执行验证。

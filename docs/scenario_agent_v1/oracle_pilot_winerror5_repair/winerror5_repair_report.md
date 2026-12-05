# WinError 5基础设施修复与恢复准备

状态：**READY_FOR_EXPLICIT_REAUTHORIZATION**；WINERROR5_ROOT_CAUSE=PARTIAL。原异常位置已确定：worker.py写SOLVING状态时调用contract.atomic中的os.replace(temp, phase.json)，发生WinError 5；model.optimize尚未执行。optimization_started.json是意图标记，不是实际优化次数证据。

## 根因与复现边界

原写入使用with上下文，替换前write/flush/fsync后的句柄已关闭；UUID临时名未见冲突，旧临时文件已完整保留。父进程WorkerBackend在轮询时读取phase.json；其read_text会正常关闭文件，但打开与关闭之间可与另一个进程的替换操作重叠。当前未发现其他运行中的pilot runner，runner.lock不存在；属性、目录与权限检查详见system_inspection.json。

两个真实Windows测试均在独立TemporaryDirectory：用CreateFileW打开只共享读、不共享DELETE的真实句柄。短暂持有0.25秒时原子替换先失败、退避后成功；持续持有时7次替换均失败，保留原目标及临时文件并传播异常。real_windows_probe_results.json保存每次实际WinError及退避记录。这确认了Windows共享冲突可触发同类错误，并验证修复；不能证明当时一定是父进程、IDE、索引器或安全软件占用。没有历史句柄追踪，具体占用进程未知，没有关闭安全防护。

## 最小改动

公共atomic函数委托atomic_io.atomic_json：唯一UUID临时文件，关闭写句柄后只对os.replace的Windows错误5/32/33有限重试，等待[0.1, 0.2, 0.4, 0.8, 1.6, 3.2]秒，共最多7次、总等待6.3秒。每次重试及耗尽均写独立JSONL日志，包含目标/临时路径、attempt、异常、等待时间和自身写句柄已关闭状态。非重试错误立即传播，写入本身错误不重试；重试耗尽仍抛异常。保持os.replace原子语义，成功后核对完整文件SHA256，不改为普通覆盖，也不包裹或再次调用优化器。

共享调用覆盖phase、intent、packet、result、checkpoint、progress、授权指针与native_io归档receipt。重试日志写入本身失败也传播，不递归调用atomic。既有solver日志ASCII暂存/复制SHA验证/删除机制保持不变。

## 61格认证保护与恢复

修复前用原runner完整验证61格：7历史复用检查原始JSON/log精确认证；54新结果重算完整整数矩阵与目标，检查OPTIMAL、objective=bound、gap=0、全部原始残差及model/RHS/日志/MPS/源SHA身份。修复后再次用相同数值规则验证。certified_cells_before.csv与after.csv的Q及checkpoint SHA一致，61格文件未被改写。

新runner绑定通过checkpoint_registry.json逐个固定旧checkpoint路径/SHA、result fingerprint及旧query signature，只承认此次独立审查的已存在结果；不是泛化接受任意旧runner。每个数值证书、原始artifact哈希仍重新验证。旧runner文件与父binding完整归档，新身份为oracle-pilot-winerror5-repair-cf229cd5bdd11bcb5ce44825410fcb0cdea3f80c0b34e0145bbd4f49ede23988。

失败格K644_T/R3_S25_D7_ABRUPT登记为PENDING_INFRASTRUCTURE_RECOVERY；原001 attempt、失败checkpoint及原授权完整保留，checkpoint另存不可变副本。只有后续显式授权时才分配新attempt预算，不将基础设施重试计为独立实验样本。本阶段没有创建新attempt或修改任何既有state文件。

Dry-run：98计划、61认证（7复用+54新增既有标签）、37 pending（1恢复+36从未执行）、重复0、授权false。14政策、7RHS、数学模型、目标、全部solver参数、180秒、3/4GB、评价指标、正式C&CG与V1完全保持原冻结内容。951个受保护原文件SHA不变。

## 回归与结束状态

原36项+新增10项共46项全部通过（失败0、跳过0）；原测试主体保留，仅将base_context放入独立临时状态目录以避免依赖正式运行是否已有结果。真实Windows复现同时纳入回归。新增测试覆盖短暂/持续冲突、不可重试异常、真实并发读占用、唯一临时名、SHA完整性、61格不变与37待恢复、授权门与不重复优化。特别验证旧失败checkpoint仍在时，新attempt已落盘的完整精确packet优先恢复，不分配重复优化。原36项继续覆盖checkpoint损坏/恢复及各类求解状态。首次修复版本及审计记录额外保留在revision1_archive，不静默覆盖身份链。

OPTIMIZE_CALLS=0、NEW_EXACT_LABELS=0、ML_FITS=0。没有导入或初始化Gurobi，没有执行剩余37格，没有授权或合并PR。后续命令见execution_commands.md；等待明确重新授权。

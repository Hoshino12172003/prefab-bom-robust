# Gate 2/T3冻结执行入口缺口

严重程度：EXECUTION_BLOCKER。阶段A通过，阶段B在实求解前BLOCK，阶段C尚不具备进入条件。

## 真实代码证据

1. `src/prefab_b1_p1/gate1.py:12`：verify_protocol要求stage=GATE_1、12任务、44调用，其他阶段直接拒绝。
2. `src/prefab_b1_p1/ledger.py:139`：Gate1Controller同样硬限定GATE_1/12/44；其授权校验也固定44，`src/prefab_b1_p1/ledger.py:235`硬限制全局44次。
3. `src/prefab_b1_p1/execution.py:144`：唯一真实SDK入口要求真实Gate1Controller且validate_live_entry通过；不能把任意新会话、假控制器或裸SDK调用作为正式授权执行。
4. 旧CLI.execute不传控制器，不能作为绕过此门的Gate 2入口。旧35例manifest代码身份属于原版，不能替换成新代码而不重新审查。
5. `src/prefab_b1_p1/exact_q.py:73`提供可注入session的静态单情景评价契约，不含真实SDK授权/执行器；`docs/b1_p1_targeted_remediation/t3_exact_q_supplemental_protocol.json:161`明确live_entry_not_enabled=true。现有Gate1 execute_authorized按鲁棒两层及其预期字段执行，不是单目标Q的可直接复用实执行接口。

临时目录中用从原清单派生的23任务/169调用描述符检查现有控制器，得到实际拒绝：`Gate 1 scope must remain12 tasks/44 calls`。拒绝发生在读取授权和创建运行目录之前。未创建true授权、未导入SDK、未修改冻结协议。证明材料见execution_entrypoint_blocker.json和本轮只读复核脚本。

## 清单关系正确

独立以原call_id扣除Gate 1已执行44行，得到原顺序的剩余169行、23实例，冻结字段planned_gate实际为GATE_2_CORE。44+169=213，原清单没有算术或任务身份冲突。gate2_execution_manifest.csv完整保留原字段/调用ID，并注明NOT_EXECUTED；这只是剩余任务清单，不是新增完成记录。

## 为什么本轮停止

附件第十一节明确禁止“修改冻结代码”，第四节要求“不得绕过任何授权控制”。本指令的条件性求解许可已被识别，但现有控制层无法表达23/169和独立8次Q阶段。改常量、冒名Gate 1、重发耗尽授权、继承后覆盖限制、monkey-patch或直接构造SDK session都会改变/绕过当前控制范围，不能视为合法执行。

因此不签发可运行的Gate 2授权，不调用任何优化；阶段B标BLOCK_GATE2，阶段C不启动。本轮不把单纯权限状态切到true当作执行器已经支持目标阶段的证明。

## 最小后续工作范围（本轮未实施）

需要单独允许执行控制层版本化扩展，并在求解前独立无求解器验收：

- 从现有213逐调用清单建立23/169专属控制器、独立授权、持久账本及相同停止/归档规则，保留Gate 1和旧代码身份。
- 为既有全PRE固定单情景Q规格增加独立8次真实SDK适配及授权门；严格区分其单目标与原鲁棒两层目标。
- 验证新代码身份、旧结果保护、预算隔离、失败计数、拒绝越权、恢复和日志归档；通过后再执行用户相应阶段许可。

不需要为解决此入口缺口改物理数学模型、BOM、35答案、风险、原213任务或Q预期。当前不实施该扩展，不新增研究机制，不伪造Gate 2/T3执行结果。

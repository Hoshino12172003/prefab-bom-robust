# fixed_terminal 接口整改

结论：PASS（终端库存固定语义）；完整第一阶段固定使用独立FULL-PRE契约。

## 调用链和变更

原版保存在`original_code/`。此前`synthetic.build_case`调用`build_direct`后再固定，直接调用`build_direct`却静默忽略`instance.fixed_terminal`。当前由`src/prefab_b1_p1/direct.py:183`统一调用`src/prefab_b1_p1/execution.py:85`；包装入口仅委托构建器，避免重复固定。同一模型重复固定相同政策幂等，冲突政策拒绝。仅接受完整终端状态键集合及非负整数数量；缺键、多键、布尔、分数、负值均拒绝。

数学语义为每个可保护状态$s$增加$X_s=\bar X_s$。该约束固定风险揭示库存，不固定采购/加工/运输数量$q$或准备期库存轨迹$J$；不能据此声称完整第一阶段政策已固定。

## 回归证据

`tests/test_b1_p1_remediation.py::InterfaceTests`覆盖原忽略参数反例、直接与包装构建器一致、固定幂等、冲突拒绝和输入资格。原先忽略固定政策时能够通过的服务3见证，在新增固定约束下被精确行残差检查拒绝。

全部35例通过`frozen_35_model_parity.csv`逐例证明原包装入口的矩阵、目标和模型指纹不变，原35例答案与文件哈希不变。通用入口修复没有改变BOM、释放、时间、库存平衡或正常运营机制。

## 防止跨风险重新优化准备行为

精确Q必须调用`exact_q.first_stage_policy`与`build_exact_q`，固定全部PRE列$q,J,X$；相同$X$下改变准备时间或流量也不允许。相同终端库存是否足以确定追索是特定数学假设下的问题，不作为本接口省略完整政策固定的理由。未支持部分终端固定；不得静默补零。

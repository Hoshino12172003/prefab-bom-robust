# B1-P1最小整改与Gate 1再准入

日期：2026-12-04（Asia/Shanghai）。决定：**PASS_TO_GATE_1**。

仅表示具备申请Gate 1有限求解授权的技术条件；当前没有执行授权，没有数值认证，B1-R未正式冻结。完成本轮后停止，等待独立复审和人工授权。

## 基线和版本保护

分支`v2.5-phase1-numerical-certification`；HEAD `02143f46cab6e6a173a0f495e21b20d21311096f`。数学依据仍为`docs/b1_architecture_refinement/02_refined_complete_model.md`的B1R.01–39；原型输入schema仍B1-P1-0.1，新实现修订B1-P1-R1。工作区包含大量未提交历史成果，不能把当前候选工作区称为已冻结Git版本。完整既有状态见`baseline_identity.json`，整改后见`final_workspace_status.txt`；本轮范围之外Git状态差异0。

旧代码身份`d1a7d6bdf89a35d6cf92cedb1b23a73f72e429273e9245c0856d594fd13d0278`；新代码身份`aa447dd8718ad9265c78db18426129c7d45bbb075502b2f3820e027dd6faffe0`。原193项清单SHA `0a53f459d5a222d692f5aac6c2fe6e1653aeadd33bb154d1d50901676767c592`，原文件及副本字节均保持。10个原源文件全部备份，实际改动其中5个；另新增exact_q、ledger、gate1三个源文件和一个针对性测试文件，详见变更映射及本轮SHA清单。没有将旧未提交成果混为新开发，也没有提交或合并PR。

## 遗留问题处置

|问题|最小处理|Gate 1结论|证据|
|---|---|---|---|
|通用构建器忽略fixed_terminal|统一构建入口生成固定行，包装器不重复固定|关闭|fixed_terminal_interface_audit.md|
|鲁棒代表解各情景服务被误读为精确Q|显式来源标记；完整PRE固定单情景max服务静态契约|语义关闭，真实数值未执行|exact_q_evaluation_contract.md|
|总配额与日核一般化范围|支持正有理非单位单偏移；其他PRE核拒绝|限定范围内关闭|quota_coefficient_scope.md|
|全局额度、恢复与停止控制|12任务44槽持久账本，身份绑定和失败停止|静态/mock关闭|staged_execution_ledger_audit.md|
|范围值不符后仍继续求解|每次端点返回立即核验|关闭|新增range mismatch测试|
|额外T3八次Q|独立8单元、全PRE政策/单情景规格及预期值|单独冻结待审，未加入Gate 1|t3_exact_q_supplemental_manifest.csv|

## 验证和边界

原170+新增38=208检查通过，失败0、跳过0；35例独立枚举一致，35模型指纹一致，20,884历史文件SHA无差异，原213次协议及35答案未改。原193清单的5项源文件有授权整改，因此通过原字节备份重建旧交付，不能说全部193活动文件原位不变。

Gate 1真实调用0，T3真实调用0，Gurobi初始化0，ML fits0。生产授权false，真实运行目录不存在。原B0完整可行域等价仍NOT_ESTABLISHED，真实案例参数BLOCK，NOVELTY_UNKNOWN。没有修改核心数学规格、风险、理论结论、B0/U0或历史结果，没有实现后悔模型、Benders/C&CG或训练方法。

## 尚未解除的限制

多日PRE核及独立总配额系数不在本次实现范围；需要时另行扩展并验证。当前恢复只支持已认证任务边界，任务内部异常保留额度后阻断。真实求解器、license和精确求解证据未测试；8次T3补充也尚无授权和实执行入口。本轮PASS不解除上述边界。

最终逐项字段见`gate1_readmission.json`，证据定位见`delivery_index.md`。

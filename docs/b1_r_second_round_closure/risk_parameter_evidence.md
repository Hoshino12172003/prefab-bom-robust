# 风险来源、实际接口与可迁移性

冻结BTO读入有限 `scenarios`。真实接口见 `risk.py`、`schema.py`、`direct.py`：S接口按采购完成日计供应能力；P接口按资源核计加工占用；D接口限制运输启动；`history_delay` 单独改变一次历史到货日；锁定准备库存由累计释放率产生 $K_{swt}=\lfloor\rho_{swt}X_s\rfloor$。风险揭示时先加入正常初始库存及 $K_{sw0}$，以后只加释放增量。未来供应减少不等于预置物料损毁；运输启动中断不等于已在途延迟。

|证据|原始定位|性质|可支持/不能支持|
|---|---|---|---|
|Toyota订购系统故障、国内工厂停产|2023-09-06公告正文第2–3段|外部企业OBSERVED_DATA|说明共因系统中断；不能推出本案例Pack产能损失比例|
|Toyota分班次恢复计划|2023-08-29公告第1–2段|外部企业OBSERVED_DATA及当时计划|28条线/14厂、次日分班恢复；不是所有资源整日归零或已证实的连续恢复曲线|
|中央发条事故影响|Toyota 2023-11-01财报媒体问答PDF8 Q11|外部官方定性事件证据|供应商事件存在；无本案例组件数量损失和恢复率|
|红海绕行|Maersk 2024-05-08 Key Ports Update第2段|ENGINEERING_ESTIMATE|远东—北欧/地中海市场Q2估计容量损失15–20%；不是本案例T1–OEM公路弧参数|

以上原始网页本轮重新检索核验，原有本地缓存仍保留；URL分别为 [Toyota原因](https://global.toyota/en/newsroom/corporate/39732568.html)、[分班恢复](https://global.toyota/en/newsroom/corporate/39708309.html)、[供应商事故问答](https://global.toyota/pages/news/images/2023/11/financial_results/20231101_financial_results_01_en.pdf)、[Maersk市场更新](https://www.maersk.com/news/articles/2024/05/08/europe-market-update-may)。原件哈希与适用性见逐族台账。不能用新闻数推概率、用日期直接推严重度、用航程增加天数推运力损失。

L1沿用原Phase2.2/U0时必须保留预置组件累计放行语义；本轮未修改U0，且不把旧L1标签自动当作B1所有供应接口。L2/P、L3/D仍需要实际资源ID、名义能力单位、时期、幅度、持续期、恢复数组的联合证据。发生时间和恢复轨迹仅在来源覆盖范围内定位，不能跨企业自动校准。

若以后采用 $\sum_jw_jz_j\le\Gamma$，$\Gamma$ 是明确定义的事件组合预算；不是发生概率，也不是当前schema已启用的数值输入。由预算生成有限轨迹需保存事件—资源映射、全有效RHS去重及互斥规则。本轮没有挑选压力值、增加风险、改事件组合或依据Q反向校准。当前事件证据可用于设计压力测试机制，但不能关闭本案例风险幅度、持续期和恢复校准。RISK_PARAMETER_STATUS=BLOCK（真实资源数值），机制代理=CONDITIONAL。

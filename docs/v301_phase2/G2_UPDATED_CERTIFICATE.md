# G2 Phase 2 数学证书

**PASS，RECEIPT 代码后端仍 BLOCKED。** 重算全部 42 条采购日期记录、32 份可行库存账。独立事件程序复核日槽容量、形成费用和完整交付。 [采购日期表](PHASE2_G2_CLOCK_ENUMERATION.csv) · [库存账](PHASE2_G2_INVENTORY_LEDGER.json)

| 试例 | Phase 2 $(z_1,z_2,z_3)$ | 原 PDF $d+1$ 重算 | 三级最优 PRE |
| --- | --- | --- | --- |
| RECOVERY_START | (0,1,0) | (0,0,0) | 无 |
| RECOVERY_RECEIPT | (1,0,0) | (1,0,0) | 无 |
| BOUNDARY_START | (1,0,1) | (1,0,1) | -1 日采购 1 |
| BOUNDARY_RECEIPT | (0,2,0) | (0,1,0) | 无 |

RECOVERY_START 的冲击中最早日 6 交付，迟 1 日，RECEIPT 可在日 5 交付。BOUNDARY_RECEIPT 缺日 $0^-$ 收货槽，-2 启动提前收到的持有使 $17/16$ 超过预算 1，因此日 3 和 4 收盘各欠 1 辆。两例二级差异均由日终公式解释。一级、三级值与三级最优 PRE 不受公式变化影响。与旧 V3.0.1 候选重算结果全部一致，START/RECEIPT 的研究语义和原案例保持。 [新旧公式精确对照](V301_PHASE2_RECOMPUTED_LEVELS.json)

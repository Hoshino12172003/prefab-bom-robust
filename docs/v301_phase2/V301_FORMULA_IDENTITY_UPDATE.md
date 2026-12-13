# Phase 2 公式与调用身份

| 文件 | SHA-256 |
| --- | --- |
| [采用公式](V301_PHASE2_FORMULA_CONVENTION.json) | c7f05e5724ad9503cbdd9d4af618e16320637f14cc08c9732c3411c1ccfe05e6 |
| [重算证书](V301_PHASE2_RECOMPUTED_LEVELS.json) | 8c4f582b38fe2ca0888655168070edc98ec029120f2f7b3a6ef1cd3dc289d63d |
| [Phase 2 候选 Manifest](../../experiments/configs/v301_direct_validation_manifest_phase2.json) | 6941ff8f5cb2864bb684fb1cf9b6eeb30aba6b98bf4e0d7c6f400973b4f9a98d |
| [历史 Manifest](../../experiments/configs/v301_direct_validation_manifest.json) | e341b65916b0e3fadfb9f768a31bab20dc42fd7605f75f3b955c265f371edf03 |

18 个候选调用一对一保留历史 ID 和摘要，用 `P2-` 区分新调用。冻结小例物理输入、时钟、风险和资源设定保持。新摘要绑定本轮公式、重算证书、静态代码版本、目标和认证锁值。每项 L2/L3 同时指向对应新前项的 ID 和摘要；真正执行仍需要它的有效最优性证书。全部新摘要相互唯一且均不同于历史。G1 6 项、G2 12 项、Case A 0 项。所有授权为 false。

原 V3.0.1 候选口径各层数值仍有效。旧 PDF 的二级结果须与本版隔离。旧 SHA-256 清单保留其生成时的源文件身份。本轮代码变更在新清单和新 Manifest 独立记录。Direct 后端与 RECEIPT 继续 BLOCKED，任何计划调用未执行。

从仓库根目录设置 `PYTHONPATH=src`，执行 `python -m prefab_v301.phase2_identity` 并传入新目录，可重新生成证书及新版 Manifest。测试已验证字节重现及完整锁链。 [生成器](../../src/prefab_v301/phase2_identity.py) · [测试](../../tests/test_v301_phase2_identity.py) · [SHA-256 清单](V301_PHASE2_SHA256_MANIFEST.txt)

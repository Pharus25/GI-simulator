# artifact:scarletproof 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:scarletproof.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 攻击力提高18% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:scarletproof.window`<br>4件套星扩散后 | event | 至少装备4件，装备者触发星扩散（前后台均可） | 十秒内暴击率提升16%，装备者的星扩散反应伤害提升40% | [open_window](../../src/gi_simulator/equipment/artifacts/scarlet_proof/mechanics.py) |
| `artifact:scarletproof.expiry`<br>窗口结束 | expiry | 十秒结束 | 清除暴击率与星扩散增伤 | [expire_scarlet_proof](../../src/gi_simulator/equipment/artifacts/scarlet_proof/mechanics.py) |

# weapon:flameforgedinsight 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:flameforgedinsight.reaction`<br>盛放的思绪 | on_event / collect | 装备者在敌人身上触发感电、月感电、绽放、月绽放、结晶或月结晶反应，且 15 秒限频就绪（后台也可触发） | 恢复 12/15/18/21/24 点元素能量（固定值），元素精通提升 60/75/90/105/120 点，持续 15 秒；每 15 秒至多触发一次 | [on_reaction](../../src/gi_simulator/equipment/weapons/flame_forged_insight/mechanics.py) |
| `weapon:flameforgedinsight.expiry`<br>盛放的思绪结束 | expiry | 15 秒持续时间或 15 秒触发冷却结束 | 元素精通加成失效或触发冷却重置 | [expire_in_place](../../src/gi_simulator/equipment/weapons/flame_forged_insight/mechanics.py) |

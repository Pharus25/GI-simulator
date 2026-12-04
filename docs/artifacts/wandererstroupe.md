# artifact:wandererstroupe 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:wandererstroupe.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素精通 +80 | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:wandererstroupe.charged_bonus`<br>法器 / 弓角色重击增伤 | collect | 至少装备4件，装备者为法器或弓角色 | 重击伤害 +35% | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/wandererstroupe/mechanics.py) |

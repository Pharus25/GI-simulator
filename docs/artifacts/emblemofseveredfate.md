# artifact:emblemofseveredfate 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:emblemofseveredfate.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素充能效率提高20% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:emblemofseveredfate.burst_bonus`<br>4件套爆发增伤 | hit | 至少装备4件，装备者的元素爆发伤害 | 按当前元素充能效率的25%提高伤害，至多75% | [burst_bonus](../../src/gi_simulator/equipment/artifacts/emblem/mechanics.py) |

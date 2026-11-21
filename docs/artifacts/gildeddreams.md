# artifact:gildeddreams 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:gildeddreams.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素精通提高80点 | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:gildeddreams.window`<br>反应后强化 | event / collect | 至少装备4件，装备者触发元素反应（后台也可），8 秒一次 | 按队友元素构成提升攻击力与元素精通，持续 8 秒 | [collect_buffs](../../src/gi_simulator/equipment/artifacts/gilded_dreams/mechanics.py) |

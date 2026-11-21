# artifact:deepwoodmemories 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:deepwoodmemories.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 草元素伤害加成 +15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:deepwoodmemories.shred`<br>草元素减抗 | on_hit | 至少装备4件，装备者的元素战技或元素爆发命中（后台也可） | 敌人草元素抗性降低 30%，持续 8 秒，不可叠加 | [shred](../../src/gi_simulator/equipment/artifacts/deepwood_memories/mechanics.py) |

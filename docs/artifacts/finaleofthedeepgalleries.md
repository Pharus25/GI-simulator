# artifact:finaleofthedeepgalleries 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:finaleofthedeepgalleries.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 冰元素伤害加成15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:finaleofthedeepgalleries.zero_energy`<br>零能量增益 | collect | 普通攻击或元素爆发伤害、当前能量为零且对应增伤未被禁用 | 对应伤害类型获得60%伤害加成 | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/finale_of_deep_galleries/mechanics.py) |
| `artifact:finaleofthedeepgalleries.opposite_lockout`<br>异类增伤禁用 | damage | 普通攻击或元素爆发造成正伤害 | 禁用另一类伤害的零能量增伤6秒 | [block_opposite_damage_bonus](../../src/gi_simulator/equipment/artifacts/finale_of_deep_galleries/mechanics.py) |

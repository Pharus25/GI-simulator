# weapon:prospectorsshovel 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:prospectorsshovel.reaction_bonus`<br>当机立断 | party_buffs | 常驻；月兆·满辉（月兆等级 >= 2）时月感电伤害额外提升 | 装备者的感电反应伤害提升 48%～96%，月感电（含直接月感电）反应伤害提升 12%～24%，满辉再提升 12%～24% | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/prospectors_shovel/mechanics.py) |

# artifact:thunderingfury 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:thunderingfury.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 雷元素伤害加成15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:thunderingfury.reactions`<br>反应伤害提升 | collect | 装备4件 | 超载、感电、超导、超绽放伤害提高 40%；超激化加成提高 20%；月感电、星超导伤害提高 20% | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/thundering_fury/mechanics.py) |
| `artifact:thunderingfury.cooldown`<br>元素战技冷却缩减 | battle | 装备4件，装备者在场触发上述反应或原激化（0.8 秒一次） | 元素战技冷却时间减少 1 秒 | [on_event](../../src/gi_simulator/equipment/artifacts/thundering_fury/battle.py) |

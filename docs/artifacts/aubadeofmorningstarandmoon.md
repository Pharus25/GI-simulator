# artifact:aubadeofmorningstarandmoon 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:aubadeofmorningstarandmoon.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素精通提高80点 | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:aubadeofmorningstarandmoon.lunar`<br>后台月曜增伤 | prepare_reaction_damage | 至少装备4件，装备者在后台，或登场未满 3 秒 | 装备者参与的月曜反应伤害提升 20%；满辉时再提升 40% | [lunar_modifiers](../../src/gi_simulator/equipment/artifacts/aubade_of_morningstar_and_moon/mechanics.py) |
| `artifact:aubadeofmorningstarandmoon.grace`<br>登场 3 秒 | switch / expiry | 装备者登场；离场或登场满 3 秒 | 登场后 3 秒内保留增伤，之后移除 | [on_switch](../../src/gi_simulator/equipment/artifacts/aubade_of_morningstar_and_moon/mechanics.py) |

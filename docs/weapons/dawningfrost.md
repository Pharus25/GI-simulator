# weapon:dawningfrost 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:dawningfrost.ca`<br>深宵的胎梦·重击 | hit / collect_buffs | 装备者在场时，重击命中敌人（不含反应伤害） | 元素精通提升，持续 10 秒，再次触发刷新持续时间 | [on_enemy_hit](../../src/gi_simulator/equipment/weapons/dawning_frost/mechanics.py) |
| `weapon:dawningfrost.skill`<br>深宵的胎梦·元素战技 | hit / collect_buffs | 装备者在场时，元素战技（点按或长按）命中敌人（不含反应伤害） | 元素精通提升，持续 10 秒，再次触发刷新持续时间（与重击效果独立） | [on_enemy_hit](../../src/gi_simulator/equipment/weapons/dawning_frost/mechanics.py) |
| `weapon:dawningfrost.expiry`<br>效果结束 | expiry | 10 秒持续时间结束 | 移除对应的元素精通提升效果 | [expire_dawning_frost](../../src/gi_simulator/equipment/weapons/dawning_frost/mechanics.py) |

# weapon:silvershowerheartstrings 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:silvershowerheartstrings.skill`<br>疗护·元素战技 | cast | 装备者在场施放元素战技 | 获得 1 层持续 25 秒的「疗护」（独立计时） | [gain_skill_stack](../../src/gi_simulator/equipment/weapons/silvershower_heartstrings/mechanics.py) |
| `weapon:silvershowerheartstrings.bond`<br>疗护·生命之契 | on_health_events | 装备者生命之契的数值增加（后台亦可触发） | 获得 1 层持续 25 秒的「疗护」（独立计时） | [gain_bond_stack](../../src/gi_simulator/equipment/weapons/silvershower_heartstrings/mechanics.py) |
| `weapon:silvershowerheartstrings.healing`<br>疗护·治疗 | healing | 装备者进行治疗（后台亦可触发） | 获得 1 层持续 20 秒的「疗护」（独立计时） | [gain_healing_stack](../../src/gi_simulator/equipment/weapons/silvershower_heartstrings/mechanics.py) |
| `weapon:silvershowerheartstrings.hp`<br>疗护·生命值 | buffs | 持有 1/2/3 层「疗护」 | 按层数提升生命值上限 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/silvershower_heartstrings/mechanics.py) |
| `weapon:silvershowerheartstrings.burst_crit`<br>疗护·爆发暴击 | buffs | 持有 3 层「疗护」或掉层后 4 秒内 | 元素爆发暴击率提升，掉层后保留 4 秒（命中时实时读取） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/silvershower_heartstrings/mechanics.py) |
| `weapon:silvershowerheartstrings.expiry`<br>疗护结束 | expiry | 各层独立持续时间或 4 秒爆发暴击保留时间结束 | 移除对应层数（若从 3 层掉落则保留爆发暴击 4 秒）或移除爆发暴击保留 | [expire_silvershower_heartstrings](../../src/gi_simulator/equipment/weapons/silvershower_heartstrings/mechanics.py) |

# weapon:theblacksword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:theblacksword.damage_bonus`<br>「正义」 | buffs | 装备者的普通攻击或重击伤害 | 伤害加成按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/the_black_sword/mechanics.py) |
| `weapon:theblacksword.heal`<br>「正义」·回复 | hit | 装备者在前台以普通攻击或重击命中且暴击，不在 5 秒冷却中 | 按该次命中面板攻击力回复装备者自身生命值，吃装备者治疗加成，并进入 5 秒冷却 | [trigger_crit_heal](../../src/gi_simulator/equipment/weapons/the_black_sword/mechanics.py) |
| `weapon:theblacksword.expiry`<br>冷却结束 | expiry | 5 秒冷却结束 | 可再次触发暴击回复 | [expire_the_black_sword](../../src/gi_simulator/equipment/weapons/the_black_sword/mechanics.py) |

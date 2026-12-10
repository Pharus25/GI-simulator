# weapon:redhornstonethresher 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:redhornstonethresher.defense`<br>御伽大王御伽话·防御力 | buffs | 常驻 | 装备者的防御力按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/redhorn_stonethresher/mechanics.py) |
| `weapon:redhornstonethresher.normal_charged_damage`<br>御伽大王御伽话·普攻重击基础伤害 | hit | 装备者的普通攻击或重击命中敌人 | 按命中时装备者防御力的精炼比例提高本次攻击的基础伤害值 | [normal_charged_hit](../../src/gi_simulator/equipment/weapons/redhorn_stonethresher/mechanics.py) |

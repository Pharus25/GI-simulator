# weapon:skywardspine 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:skywardspine.crit`<br>斫断黑翼的利齿·暴击率 | buffs | 常驻 | 暴击率按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/skyward_spine/mechanics.py) |
| `weapon:skywardspine.attack_speed`<br>斫断黑翼的利齿·攻速 | battle | 按帧战斗常驻 | 普通攻击速度按精炼提升 12% | [attack_speed](../../src/gi_simulator/equipment/weapons/skyward_spine/battle.py) |
| `weapon:skywardspine.vacuum_blade`<br>真空刃 | battle | 装备者在场时普通攻击或重击命中敌人，50% 概率触发，每 2 秒至多一次 | 一帧后在小范围内造成额外攻击力比例物理伤害 | [resolved](../../src/gi_simulator/equipment/weapons/skyward_spine/battle.py) |

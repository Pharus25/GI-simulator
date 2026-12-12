# weapon:skywardblade 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:skywardblade.crit`<br>穿刺高天的利齿·暴击率 | buffs | 常驻 | 暴击率按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/skyward_blade/mechanics.py) |
| `weapon:skywardblade.window`<br>破空之势 | cast | 装备者在场时施放元素爆发 | 获得十二秒破空之势（不模拟移动速度提升） | [open_window](../../src/gi_simulator/equipment/weapons/skyward_blade/mechanics.py) |
| `weapon:skywardblade.attack_speed`<br>破空之势·攻速 | battle | 按帧战斗中，破空之势期间 | 装备者普通攻击速度按精炼提升（gcsim 同） | [attack_speed](../../src/gi_simulator/equipment/weapons/skyward_blade/battle.py) |
| `weapon:skywardblade.extra_damage`<br>破空之势·额外伤害 | battle | 按帧战斗中，破空之势期间装备者的普通攻击或重击命中 | 一帧后额外造成攻击力按精炼比例的物理伤害（gcsim 同，无冷却） | [resolved](../../src/gi_simulator/equipment/weapons/skyward_blade/battle.py) |
| `weapon:skywardblade.expiry`<br>破空之势结束 | expiry | 十二秒结束 | 破空之势结束 | [expire_skyward_blade](../../src/gi_simulator/equipment/weapons/skyward_blade/mechanics.py) |

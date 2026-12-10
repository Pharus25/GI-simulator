# weapon:hunterspath 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:hunterspath.elemental_bonus`<br>兽径的终点·全元素伤害加成 | buffs | 常驻 | 所有元素伤害加成按精炼提高 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/hunters_path/mechanics.py) |
| `weapon:hunterspath.hunt`<br>无休止的狩猎 | hit | 重击命中敌人且不在十二秒冷却中 | 获得持续 10 秒或生效 12 次的无休止的狩猎（触发当次不计入，每 12 秒至多一次） | [trigger_hunt](../../src/gi_simulator/equipment/weapons/hunters_path/mechanics.py) |
| `weapon:hunterspath.charged_damage`<br>无休止的狩猎·重击基础伤害 | hit | 持有无休止的狩猎时重击命中敌人 | 按命中时装备者元素精通的精炼比例提高本次重击基础伤害值，并消耗 1 次 | [charged_attack_hit](../../src/gi_simulator/equipment/weapons/hunters_path/mechanics.py) |
| `weapon:hunterspath.expiry`<br>无休止的狩猎与冷却到期 | expiry | 十秒持续时间或十二秒冷却结束 | 移除剩余次数或恢复可再次触发 | [expire_hunters_path](../../src/gi_simulator/equipment/weapons/hunters_path/mechanics.py) |

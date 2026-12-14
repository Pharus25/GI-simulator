# weapon:hereticsmoltenblade 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:hereticsmoltenblade.skill_atk`<br>独光的赐坠 | on_cast | 装备者在场施放元素战技（后续动作不触发），14 秒限频 | 获得持续 14 秒的「映落瞳中的初光」，按上一秒移动距离在最低～最高攻击力加成间线性插值（满加成需 7 米；本引擎不模拟移动距离，按帧战斗中取最低值，可通过显式接口记录距离） | [on_skill_cast](../../src/gi_simulator/equipment/weapons/heretics_molten_blade/mechanics.py) |
| `weapon:hereticsmoltenblade.switch_clear`<br>映落瞳中的初光·退场移除 | on_switch | 装备者退场 | 移除「映落瞳中的初光」（14 秒限频继续计时，重新登场不恢复） | [clear_on_leave](../../src/gi_simulator/equipment/weapons/heretics_molten_blade/mechanics.py) |

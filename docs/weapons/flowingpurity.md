# weapon:flowingpurity 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:flowingpurity.skill_eledmg_and_bond`<br>未完的杰作 | on_cast / expiry | 装备者在场施放元素战技（10 秒内置冷却未生效时） | 获得 8%～16% 全元素伤害加成（不含物理），持续 15 秒，并赋予生命值上限 24% 的生命之契，进入 10 秒冷却 | [on_skill_cast](../../src/gi_simulator/equipment/weapons/flowing_purity/mechanics.py) |
| `weapon:flowingpurity.bond_clear_eledmg`<br>未完的杰作·生命之契清除 | on_health_events | 武器的契约状态仍在，且装备者的生命之契被治疗清除到 0 | 按清除总量每 1000 点提供 2%～4% 全元素伤害加成（至多 12%～24%），持续 15 秒，并清除契约状态 | [on_bond_change](../../src/gi_simulator/equipment/weapons/flowing_purity/mechanics.py) |
| `weapon:flowingpurity.icd`<br>冷却结束 | expiry | 10 秒（600 帧）内置冷却结束（到期帧仍冷却，下一帧就绪） | 恢复施放元素战技触发增伤与赋予生命之契的资格 | [expire_in_place](../../src/gi_simulator/equipment/weapons/flowing_purity/mechanics.py) |

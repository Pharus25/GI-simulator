# weapon:polarstar 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:polarstar.skill_burst_bonus`<br>极昼的先兆者·战技与爆发增伤 | buffs | 常驻 | 元素战技和元素爆发造成的伤害按精炼提高 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/polar_star/mechanics.py) |
| `weapon:polarstar.stacks`<br>白夜极星 | hit | 装备者在场时，普通攻击、重击、元素战技或元素爆发命中敌人 | 产生对应类型的 1 层白夜极星（各自独立持续 12 秒），按总层数提高攻击力 | [gain_stack](../../src/gi_simulator/equipment/weapons/polar_star/mechanics.py) |
| `weapon:polarstar.expiry`<br>白夜极星到期 | expiry | 某类白夜极星持续 12 秒到期 | 移除对应类型的白夜极星层数 | [expire_polar_star](../../src/gi_simulator/equipment/weapons/polar_star/mechanics.py) |

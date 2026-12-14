# weapon:calamityofeshu 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:calamityofeshu.shielded_bonus`<br>弥漫的边界 | hit_buffs | 装备者在场且处于护盾庇护下时，造成普通攻击或重击伤害 | 普通攻击和重击造成的伤害提升、暴击率提升 | [hit_shielded_buffs](../../src/gi_simulator/equipment/weapons/calamity_of_eshu/mechanics.py) |

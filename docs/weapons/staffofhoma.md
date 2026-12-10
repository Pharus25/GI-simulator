# weapon:staffofhoma 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:staffofhoma.hp`<br>无羁的朱赤之蝶 | buffs | 装备者 | 生命值提升；按生命值上限获得攻击力，生命值低于 50% 时再按生命值上限获得攻击力 | [homa_buffs](../../src/gi_simulator/equipment/weapons/staff_of_homa/mechanics.py) |

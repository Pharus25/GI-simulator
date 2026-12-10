# weapon:tomeoftheeternalflow 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:tomeoftheeternalflow.hp`<br>万世的浪涛·生命值 | buffs | 装备者 | 生命值提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/tome_of_the_eternal_flow/mechanics.py) |
| `weapon:tomeoftheeternalflow.stacks`<br>万世的浪涛·叠层 | on_health_events | 装备者在场时当前生命值变化（0.3 秒一次） | 重击伤害每层提升，4 秒，至多 3 层；3 层时恢复能量（12 秒一次） | [on_health_events](../../src/gi_simulator/equipment/weapons/tome_of_the_eternal_flow/mechanics.py) |

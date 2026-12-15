# weapon:cloudforged 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:cloudforged.stacks`<br>镌岩为坊 | energy / collect | 装备者的元素能量实际减少（施放元素爆发消耗能量、能量被扣除；能量为 0 时被扣除不算）；前台后台均可；层数已过期时先清零 | 叠 1 层（至多 2 层），每层元素精通提升 40/50/60/70/80 点，持续 18 秒，每次触发刷新持续时间 | [gain_stack_in_place](../../src/gi_simulator/equipment/weapons/cloudforged/mechanics.py) |
| `weapon:cloudforged.expiry`<br>效果结束 | expiry | 18 秒内没有再次触发 | 层数清零 | [expire_in_place](../../src/gi_simulator/equipment/weapons/cloudforged/mechanics.py) |

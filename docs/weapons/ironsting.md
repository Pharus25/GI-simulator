# weapon:ironsting 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:ironsting.stacks`<br>伤害提升 | on_hit / collect | 装备者造成元素伤害，1 秒一次 | 叠加一层（至多 2 层，6 秒），每层伤害提升 | [gain_stack](../../src/gi_simulator/equipment/weapons/iron_sting/mechanics.py) |
| `weapon:ironsting.expiry`<br>效果结束 | expiry | 6 秒内未再次叠加，或限频结束 | 移除层数或恢复可触发 | [expire_in_place](../../src/gi_simulator/equipment/weapons/iron_sting/mechanics.py) |

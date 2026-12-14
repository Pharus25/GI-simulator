# weapon:silverlight 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:silverlight.stack`<br>翦霞照水 | on_cast | 装备者在场施放元素战技（后续动作不触发），0.2 秒限频 | 获得 1 层持续 12 秒的元素精通提升（至多 2 层，每层独立计时，满层覆盖最早一层） | [gain_stack](../../src/gi_simulator/equipment/weapons/silverlight/mechanics.py) |

# weapon:sharpshootersoath 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:sharpshootersoath.weak_point`<br>精准 | hit_buffs | 命中要害（action.params.weakspot == 1 或显式输入 weak_point_hit=True），不限伤害类型与前后台 | 针对要害造成的伤害提高 24%/30%/36%/42%/48% | [hit_weak_point_bonus](../../src/gi_simulator/equipment/weapons/sharpshooters_oath/mechanics.py) |

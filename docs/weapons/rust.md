# weapon:rust 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:rust.bonus`<br>速射弓斗 | hit_buffs | 普通攻击或重击造成非反应伤害（命中时读取） | 普通攻击伤害按精炼提升 40%/50%/60%/70%/80%，重击伤害下降 10% | [hit_buffs](../../src/gi_simulator/equipment/weapons/rust/mechanics.py) |

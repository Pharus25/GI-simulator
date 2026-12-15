# weapon:ferrousshadow 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:ferrousshadow.charged_damage_bonus`<br>不屈 | hit | 装备者重击命中时，当前生命值比例低于 70%/75%/80%/85%/90%（不限在场；抗打断不模拟） | 重击伤害提高 30%/35%/40%/45%/50% | [hit_charged_damage_bonus](../../src/gi_simulator/equipment/weapons/ferrous_shadow/mechanics.py) |

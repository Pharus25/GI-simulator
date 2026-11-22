# weapon:athousandblazingsuns 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:athousandblazingsuns.brilliance`<br>焚光 | on_cast / buffs | 装备者在场施放元素战技或元素爆发（10 秒一次） | 暴击伤害与攻击力提升 6 秒；夜魂加持期间效果提高 75% | [start](../../src/gi_simulator/equipment/weapons/thousand_blazing_suns/mechanics.py) |
| `weapon:athousandblazingsuns.extend`<br>焚光·延长 | on_hit | 焚光期间普通攻击或重击造成元素伤害（1 秒一次） | 持续时间延长 2 秒，至多延长 3 次 | [extend](../../src/gi_simulator/equipment/weapons/thousand_blazing_suns/mechanics.py) |

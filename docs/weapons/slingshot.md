# weapon:slingshot 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:slingshot.bonus`<br>弹弓 | hit_buffs | 装备者的普通攻击与重击命中（不含达达利亚近战形态普攻/重击、恰斯卡带夜魂标签的普攻/重击） | 命中帧与发射（锁面板）帧之差 ≤ 18 帧时伤害提高 36%/42%/48%/54%/60%；＞ 18 帧时伤害下降 10% | [hit_damage_bonus](../../src/gi_simulator/equipment/weapons/slingshot/mechanics.py) |

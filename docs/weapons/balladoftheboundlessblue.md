# weapon:balladoftheboundlessblue 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:balladoftheboundlessblue.stacks`<br>蔚蓝深空 | on_hit / collect | 装备者在前台以普通攻击或重击命中敌人（每 0.3 秒至多触发一次） | 获得 1 层增益（至多 3 层），持续 6 秒并刷新持续时间；每层提升普通攻击伤害 8%～16%、重击伤害 6%～12%（命中时实时读取） | [on_weapon_hit](../../src/gi_simulator/equipment/weapons/ballad_of_the_boundless_blue/mechanics.py) |
| `weapon:balladoftheboundlessblue.expiry`<br>效果结束 | expiry | 6 秒持续时间结束或 0.3 秒内置冷却结束（到期帧仍生效，下一帧失效） | 清除增伤层数或恢复触发冷却 | [expire_ballad_of_the_boundless_blue](../../src/gi_simulator/equipment/weapons/ballad_of_the_boundless_blue/mechanics.py) |

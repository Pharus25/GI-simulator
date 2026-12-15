# weapon:scionoftheblazingsun 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:scionoftheblazingsun.sunfire_arrow`<br>阳炎古道·阳炎矢 | battle | 装备者在场，重击命中敌人且不在 10 秒冷却中 | 15 帧后快照面板并降下阳炎矢，造成 60%～120% 攻击力的物理伤害（武器伤害），命中时施加 10 秒灼心，并进入 10 秒冷却 | [resolved](../../src/gi_simulator/equipment/weapons/scion_of_the_blazing_sun/battle.py) |
| `weapon:scionoftheblazingsun.heartsearer`<br>阳炎古道·灼心 | hit_buffs | 装备者的重击命中处于灼心状态下的敌人 | 重击造成的伤害提升 28%～56% | [hit_buffs](../../src/gi_simulator/equipment/weapons/scion_of_the_blazing_sun/mechanics.py) |

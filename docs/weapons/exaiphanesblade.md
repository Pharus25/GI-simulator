# weapon:exaiphanesblade 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:exaiphanesblade.crit_damage`<br>旅者之路·元素共鸣 | buffs | 旅行者装备，精炼 2 起 | 暴击伤害提升 6% × 共鸣过的元素数（按 gcsim 默认 7 种） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/exaiphanes_blade/mechanics.py) |
| `weapon:exaiphanesblade.hit`<br>旅者之路 | hit | 旅行者装备，自己的攻击命中敌人（前后台均可），不在 5 秒冷却中 | 八秒内攻击力按精炼提升，并恢复元素能量 | [on_traveler_hit](../../src/gi_simulator/equipment/weapons/exaiphanes_blade/mechanics.py) |
| `weapon:exaiphanesblade.expiry`<br>效果结束 | expiry | 八秒或五秒冷却结束 | 攻击力提升结束或可再次触发 | [expire_exaiphanes](../../src/gi_simulator/equipment/weapons/exaiphanes_blade/mechanics.py) |

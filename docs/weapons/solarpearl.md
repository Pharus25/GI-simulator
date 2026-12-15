# weapon:solarpearl 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:solarpearl.skill_burst_dmg`<br>日月辉·元素战技与元素爆发增伤 | on_hit / collect | 装备者在前台以普通攻击命中敌人（不含反应伤害） | 6 秒内元素战技与元素爆发造成的伤害提高 20%/25%/30%/35%/40%，再次触发刷新持续时间（命中时实时读取） | [on_weapon_hit](../../src/gi_simulator/equipment/weapons/solar_pearl/mechanics.py) |
| `weapon:solarpearl.normal_dmg`<br>日月辉·普通攻击增伤 | on_hit / collect | 装备者在前台以元素战技（含点按与长按）或元素爆发命中敌人（不含反应伤害） | 6 秒内普通攻击造成的伤害提高 20%/25%/30%/35%/40%，再次触发刷新持续时间（命中时实时读取） | [on_weapon_hit](../../src/gi_simulator/equipment/weapons/solar_pearl/mechanics.py) |
| `weapon:solarpearl.expiry`<br>增益到期 | expiry | 6 秒（360 帧）持续时间结束（到期帧仍生效，下一帧失效） | 清除对应的伤害加成 | [expire_in_place](../../src/gi_simulator/equipment/weapons/solar_pearl/mechanics.py) |

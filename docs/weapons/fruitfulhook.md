# weapon:fruitfulhook 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:fruitfulhook.plunge_crit`<br>坠枝之重 | hit_buffs | 装备者造成下落攻击伤害时（gcsim AttackMod，按攻击标签 plunge 判断） | 下落攻击暴击率提升 16%/20%/24%/28%/32% | [hit_buffs](../../src/gi_simulator/equipment/weapons/fruitful_hook/mechanics.py) |
| `weapon:fruitfulhook.plunge_hit_bonus`<br>坠枝之重 | hit / hit_buffs | 装备者的下落攻击命中敌人后（不检查在场；本段伤害算完后触发） | 普通攻击、重击、下落攻击造成的伤害提升 16%/20%/24%/28%/32%，持续 10 秒，重复命中刷新 | [on_plunge_hit](../../src/gi_simulator/equipment/weapons/fruitful_hook/mechanics.py) |
| `weapon:fruitfulhook.expiry`<br>坠枝之重结束 | expiry | 10 秒持续时间结束 | 普通攻击、重击、下落攻击伤害加成失效 | [expire_in_place](../../src/gi_simulator/equipment/weapons/fruitful_hook/mechanics.py) |

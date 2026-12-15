# weapon:dragonsbane 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:dragonsbane.damage_bonus`<br>踏火止水 | hit | 本次命中反应前敌人处于水元素或火元素影响下（含燃烧、感电及冻结后剩余水元素；按 HitContext.enemy_auras 判断） | 造成的伤害提高 20%/24%/28%/32%/36% | [hit_damage_bonus](../../src/gi_simulator/equipment/weapons/dragonsbane/mechanics.py) |

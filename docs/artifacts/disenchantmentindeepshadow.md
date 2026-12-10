# artifact:disenchantmentindeepshadow 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:disenchantmentindeepshadow.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 攻击力提高18% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:disenchantmentindeepshadow.reaction_bonus`<br>4件套超导与星超导伤害 | collect | 至少装备4件，装备者参与的超导或星超导伤害 | 超导反应伤害提升80%，星超导提升40% | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/disenchantment_in_deep_shadow/mechanics.py) |
| `artifact:disenchantmentindeepshadow.crit`<br>4件套命中暴击率 | hit | 至少装备4件，敌人带有超导减抗（含星超导领域） | 装备者本次攻击暴击率提高16% | [hit_crit_bonus](../../src/gi_simulator/equipment/artifacts/disenchantment_in_deep_shadow/mechanics.py) |

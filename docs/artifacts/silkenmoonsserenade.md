# artifact:silkenmoonsserenade 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:silkenmoonsserenade.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素充能效率提高20% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:silkenmoonsserenade.devotion`<br>月辉明光·崇信 | on_hit / on_reaction_damage | 至少装备4件，装备者造成元素伤害，且队伍月兆至少为初辉 | 全队元素精通按月兆提升（初辉 60、满辉 120），持续 8 秒；期间全队月曜反应伤害提升 10%，不可叠加 | [grant_devotion](../../src/gi_simulator/equipment/artifacts/silken_moons_serenade/mechanics.py) |

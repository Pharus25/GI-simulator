# weapon:beyondthechrysalis 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:beyondthechrysalis.sequence`<br>破茧的自由舞 | cast | 装备者在场施放元素战技或元素爆发 | 依次获得忠忱之风、叛弃之风、丰获之风中的下一种 | [advance_sequence](../../src/gi_simulator/equipment/weapons/beyond_the_chrysalis/mechanics.py) |
| `weapon:beyondthechrysalis.devotion`<br>忠忱之风 | collect | 处于忠忱之风（10 秒） | 装备者暴击伤害按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/beyond_the_chrysalis/mechanics.py) |
| `weapon:beyondthechrysalis.defiance`<br>叛弃之风 | prepare_reaction_damage | 处于叛弃之风（10 秒） | 装备者造成的星扩散反应伤害按精炼提升 | [stellar_swirl_modifiers](../../src/gi_simulator/equipment/weapons/beyond_the_chrysalis/mechanics.py) |
| `weapon:beyondthechrysalis.plenty`<br>丰获之风 | cast | 轮到丰获之风且不在 4 秒限频中 | 为装备者恢复元素能量（未恢复时顺序照常推进，gcsim 同） | [advance_sequence](../../src/gi_simulator/equipment/weapons/beyond_the_chrysalis/mechanics.py) |
| `weapon:beyondthechrysalis.reset`<br>退场重置 | switch | 装备者退场 | 移除上述效果并重置顺序（含能量限频，gcsim 同） | [reset_on_leave](../../src/gi_simulator/equipment/weapons/beyond_the_chrysalis/mechanics.py) |
| `weapon:beyondthechrysalis.expiry`<br>效果结束 | expiry | 忠忱之风、叛弃之风十秒或能量限频结束 | 清除对应效果 | [expire_chrysalis](../../src/gi_simulator/equipment/weapons/beyond_the_chrysalis/mechanics.py) |

# weapon:mistsplitterreforged 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:mistsplitterreforged.elemental_bonus`<br>所有元素伤害加成 | collect | 装备即生效 | 所有元素伤害加成按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/mistsplitter_reforged/mechanics.py) |
| `weapon:mistsplitterreforged.emblem`<br>雾切之巴印 | collect | 普攻（含重击，gcsim）造成元素伤害后 5 秒、在场施放元素爆发后 10 秒、元素能量未满（需提供当前能量；无元素能量的角色常驻此层，gcsim）各计一层 | 按层数获得自身元素类型的伤害加成 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/mistsplitter_reforged/mechanics.py) |
| `weapon:mistsplitterreforged.expiry`<br>巴印结束 | expiry | 普攻或爆发巴印的持续时间结束 | 清除对应巴印 | [expire_mistsplitter](../../src/gi_simulator/equipment/weapons/mistsplitter_reforged/mechanics.py) |

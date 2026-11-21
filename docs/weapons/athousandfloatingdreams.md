# weapon:athousandfloatingdreams 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:athousandfloatingdreams.self`<br>同异元素提升 | collect | 按队伍中其他角色与装备者元素是否相同 | 相同：元素精通提升；不同：装备者元素伤害加成提升（各至多 3 层） | [party_mastery_buffs](../../src/gi_simulator/equipment/weapons/thousand_floating_dreams/mechanics.py) |
| `weapon:athousandfloatingdreams.party`<br>队伍元素精通 | collect | 装备者以外的队伍角色 | 元素精通提升（多把可叠加） | [party_mastery_buffs](../../src/gi_simulator/equipment/weapons/thousand_floating_dreams/mechanics.py) |

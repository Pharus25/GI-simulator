# artifact:defenderswill 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:defenderswill.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 防御力提高30% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:defenderswill.party_resistance`<br>4件套队伍元素抗性 | incoming_damage | 至少装备4件，装备者受到的伤害的元素与某名队伍角色的元素相同 | 该元素抗性提升30%（与其他抗性提升相加后按抗性乘区换算受到的伤害，自身基础抗性按 0%） | [party_resistance](../../src/gi_simulator/equipment/artifacts/defenderswill/mechanics.py) |

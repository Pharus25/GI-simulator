# artifact:instructor 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:instructor.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素精通提高80点 | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:instructor.party_mastery`<br>4件套全队元素精通 | event | 至少装备4件且装备者当前在场，装备者触发元素反应（燃烧进行中的再次附着除外） | 队伍中所有角色的元素精通提高120点，持续8秒；重复触发刷新持续时间，多名装备者不叠加 | [grant_party_mastery](../../src/gi_simulator/equipment/artifacts/instructor/mechanics.py) |

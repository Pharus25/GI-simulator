# artifact:archaicpetra 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:archaicpetra.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 岩元素伤害加成提升15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:archaicpetra.party_elemental_bonus`<br>4件套全队元素伤害加成 | event | 至少装备4件且装备者当前在场，收到结晶护盾事件或月结晶反应事件 | 全队获得对应元素（月结晶固定为水元素）伤害加成35%，持续10秒；同时只能存在一种，新触发覆盖旧元素并重新计时 | [grant_party_elemental_bonus](../../src/gi_simulator/equipment/artifacts/archaicpetra/mechanics.py) |

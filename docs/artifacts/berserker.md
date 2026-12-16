# artifact:berserker 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:berserker.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 暴击率提高12% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:berserker.low_hp_crit_rate`<br>4件套低生命值暴击率 | collect | 至少装备4件，装备者当前生命值低于70%（读取 health_states；未初始化生命值时视为满血） | 暴击率额外提升24% | [collect_low_hp_buffs](../../src/gi_simulator/equipment/artifacts/berserker/mechanics.py) |

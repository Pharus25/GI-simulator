# weapon:jadevista 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:jadevista.party_stats`<br>缀夜为烛 | party_buffs | 队伍中除装备者外的其余成员按元素类型是否与装备者相同计层（总计至多 3 层，同元素优先） | 每名同元素队友提升元素精通，每名异元素队友提升攻击力百分比 | [party_element_buffs](../../src/gi_simulator/equipment/weapons/jade_vista/mechanics.py) |

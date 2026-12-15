# weapon:prospectorsdrill 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:prospectorsdrill.symbols`<br>石匠号子·团结标记 | on_party_healing / expiry | 装备者受到实际恢复量大于 0 的治疗或进行实际恢复量大于 0 的治疗（后台也可获得，全队治疗逐个受治疗者计层） | 获得 1 枚团结标记（至多 3 枚，共用 30 秒持续时间，每次获得刷新） | [gain_symbols](../../src/gi_simulator/equipment/weapons/prospectors_drill/mechanics.py) |
| `weapon:prospectorsdrill.struggle`<br>石匠号子·抗争 | on_cast | 装备者在场施放元素战技或元素爆发且拥有至少 1 枚团结标记（15 秒限频，后续动作不触发） | 消耗全部团结标记，每枚标记提升 3%～7% 攻击力与 7%～13% 所有元素伤害加成，持续 10 秒 | [cast_handler](../../src/gi_simulator/equipment/weapons/prospectors_drill/mechanics.py) |
| `weapon:prospectorsdrill.expiry`<br>标记或限频结束 | expiry | 30 秒团结标记或 15 秒限频结束 | 清空未消耗的团结标记或恢复抗争触发资格 | [expire_in_place](../../src/gi_simulator/equipment/weapons/prospectors_drill/mechanics.py) |

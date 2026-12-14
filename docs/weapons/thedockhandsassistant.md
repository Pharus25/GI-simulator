# weapon:thedockhandsassistant 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:thedockhandsassistant.symbols`<br>船工号子·坚忍标记 | on_party_healing / expiry | 装备者受到非零治疗或进行非零治疗（后台也可获得，全队治疗逐个受治疗者计层） | 获得 1 枚坚忍标记（至多 3 枚，共用 30 秒持续时间，每次获得刷新） | [gain_symbols](../../src/gi_simulator/equipment/weapons/the_dockhands_assistant/mechanics.py) |
| `weapon:thedockhandsassistant.roused`<br>船工号子·奋起 | on_cast / battle | 装备者在场施放元素战技或元素爆发且拥有至少 1 枚坚忍标记（15 秒限频，后续动作不触发） | 消耗全部坚忍标记，按消耗枚数提升元素精通 10 秒，并在 2 秒后为装备者恢复能量（切人后仍生效） | [cast_handler](../../src/gi_simulator/equipment/weapons/the_dockhands_assistant/mechanics.py) |
| `weapon:thedockhandsassistant.expiry`<br>标记或限频结束 | expiry | 30 秒坚忍标记或 15 秒限频结束 | 清空未消耗的坚忍标记或恢复奋起触发资格 | [expire_in_place](../../src/gi_simulator/equipment/weapons/the_dockhands_assistant/mechanics.py) |

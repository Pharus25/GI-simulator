# weapon:keyofkhajnisut 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:keyofkhajnisut.hp`<br>生命值 | collect | 装备即生效 | 生命值提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/key_of_khaj_nisut/mechanics.py) |
| `weapon:keyofkhajnisut.stacks`<br>宏大诗篇 | on_hit | 元素战技命中，0.3 秒一次 | 叠加一层（至多 3 层，20 秒）：元素精通按生命值上限提升（叠加时计算） | [gain_stack](../../src/gi_simulator/equipment/weapons/key_of_khaj_nisut/mechanics.py) |
| `weapon:keyofkhajnisut.party`<br>宏大诗篇·队伍 | on_hit / collect | 叠加至 3 层或刷新 3 层 | 全队元素精通按装备者生命值上限提升，持续 20 秒（施加时计算） | [party_mastery_buffs](../../src/gi_simulator/equipment/weapons/key_of_khaj_nisut/mechanics.py) |
| `weapon:keyofkhajnisut.expiry`<br>效果结束 | expiry | 宏大诗篇或队伍效果结束、限频恢复 | 移除效果 | [expire_in_place](../../src/gi_simulator/equipment/weapons/key_of_khaj_nisut/mechanics.py) |

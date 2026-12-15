# weapon:chainbreaker 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:chainbreaker.chainbreaker`<br>花与落羽的长歌 | party_buffs | 队伍中每有一名纳塔角色或与装备者元素类型不同的角色（含装备者自身，同时满足只计 1 次） | 每名符合条件的角色提升 4.8%～9.6% 攻击力；不少于 3 名时元素精通提升 24～48 点 | [chainbreaker_buffs](../../src/gi_simulator/equipment/weapons/chainbreaker/mechanics.py) |

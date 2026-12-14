# weapon:moonweaversdawn 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:moonweaversdawn.burst_damage`<br>秘银的血告 | buffs | 装备者造成元素爆发伤害（含后台）；元素能量上限 ≤60 / ≤40 时额外提升（取较高档，不叠加；无能量角色按 0 计） | 元素爆发造成的伤害提高，并按能量上限档位获得额外伤害提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/moonweavers_dawn/mechanics.py) |

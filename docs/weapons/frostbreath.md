# weapon:frostbreath 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:frostbreath.reaction_buff`<br>万顷一掷 | on_event / collect | 装备者触发冰元素或水元素相关反应（融化、冻结、碎冰、超导、冰/水扩散、冰/水结晶、蒸发、感电、绽放、月感电、月绽放、月结晶、星超导、星扩散；后台也可触发），16 秒一次 | 15 秒内装备者攻击力提升 20%/25%/30%/35%/40%，并为队伍中自己的其他角色恢复 6/7.5/9/10.5/12 点元素能量 | [on_reaction](../../src/gi_simulator/equipment/weapons/frostbreath/mechanics.py) |
| `weapon:frostbreath.expiry`<br>效果结束 | expiry | 15 秒攻击力加成结束，或 16 秒限频结束 | 移除攻击力加成或恢复可触发状态 | [expire_in_place](../../src/gi_simulator/equipment/weapons/frostbreath/mechanics.py) |

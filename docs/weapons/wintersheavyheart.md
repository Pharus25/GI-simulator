# weapon:wintersheavyheart 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:wintersheavyheart.normal`<br>银染的血契 | party_buffs | 装备者未处于「辉映·星烁」时，按队伍中冰元素角色数（至多 4）与雷元素角色数（合计至多 4）计算 | 每位冰元素角色提升装备者元素精通，每位雷元素角色提升装备者攻击力 | [collect_buffs](../../src/gi_simulator/equipment/weapons/winters_heavy_heart/mechanics.py) |
| `weapon:wintersheavyheart.radiance`<br>银染的血契·辉映·星烁 | party_buffs | 装备者处于「辉映·星烁」时，按队伍中冰元素与雷元素角色总数（至多 4）计算 | 改为每位提升装备者元素精通，且提升装备者造成的星烁反应伤害（无攻击力加成） | [collect_buffs](../../src/gi_simulator/equipment/weapons/winters_heavy_heart/mechanics.py) |

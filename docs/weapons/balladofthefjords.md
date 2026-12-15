# weapon:balladofthefjords 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:balladofthefjords.em_boost`<br>冰原的诸多故事 | party_buffs | 队伍中存在至少三种不同元素类型的角色（含装备者自身；旅行者按当前元素计） | 常驻提升装备者 120/150/180/210/240 点元素精通 | [party_em_buffs](../../src/gi_simulator/equipment/weapons/ballad_of_the_fjords/mechanics.py) |

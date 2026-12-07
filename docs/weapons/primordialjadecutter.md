# weapon:primordialjadecutter 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:primordialjadecutter.hp`<br>护国的无垢之心 | buffs | 常驻 | 生命值提升；按装备者生命值上限的比例获得攻击力（按不含换算结果的生命值上限，gcsim 同） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/primordial_jade_cutter/mechanics.py) |

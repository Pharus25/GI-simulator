# artifact:thundersoother 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:thundersoother.electro_damage`<br>4件套雷元素影响增伤 | hit | 至少装备4件，本次命中时敌人处于雷元素影响下 | 造成的伤害提升35% | [hit_damage_bonus](../../src/gi_simulator/equipment/artifacts/thundersoother/mechanics.py) |

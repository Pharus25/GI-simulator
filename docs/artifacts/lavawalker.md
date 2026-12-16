# artifact:lavawalker 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:lavawalker.pyro_resistance`<br>2件套火元素抗性 | incoming_damage | 至少装备2件，装备者受到火元素伤害 | 火元素抗性提高40%（自身基础抗性按 0%，与其他抗性提升相加后按抗性乘区换算） | [pyro_resistance](../../src/gi_simulator/equipment/artifacts/lavawalker/mechanics.py) |
| `artifact:lavawalker.pyro_damage`<br>4件套火元素影响增伤 | hit | 至少装备4件，本次命中时敌人处于火元素影响下 | 造成的伤害提升35% | [hit_damage_bonus](../../src/gi_simulator/equipment/artifacts/lavawalker/mechanics.py) |

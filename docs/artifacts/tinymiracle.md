# artifact:tinymiracle 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:tinymiracle.all_resistance`<br>2件套元素抗性 | incoming_damage | 至少装备2件，装备者受到元素伤害 | 所有元素抗性提高20%（自身基础抗性按 0%，与其他抗性提升相加后按抗性乘区换算） | [resistance_bonus](../../src/gi_simulator/equipment/artifacts/tinymiracle/mechanics.py) |
| `artifact:tinymiracle.hit_resistance`<br>4件套受击元素抗性 | health | 至少装备4件，装备者受到元素伤害且不在上一次触发后的10秒内 | 该元素抗性提升30%，持续10秒（之后的受击才享受） | [on_health_events](../../src/gi_simulator/equipment/artifacts/tinymiracle/mechanics.py) |

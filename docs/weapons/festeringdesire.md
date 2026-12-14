# weapon:festeringdesire 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:festeringdesire.skill`<br>无尽的渴慕 | buffs | 装备者的元素战技伤害 | 伤害与暴击率按精炼提升 | [skill_buffs](../../src/gi_simulator/equipment/weapons/festering_desire/mechanics.py) |

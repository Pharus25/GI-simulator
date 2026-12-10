# weapon:amosbow 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:amosbow.bonus`<br>矢志不忘 | hit_buffs | 装备者的普通攻击与重击 | 伤害提升；箭矢每飞行 0.1 秒再提升一层（至多 5 层，按组件的飞行时间） | [hit_buffs](../../src/gi_simulator/equipment/weapons/amos_bow/mechanics.py) |

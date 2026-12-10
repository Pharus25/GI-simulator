# weapon:skywardatlas 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:skywardatlas.elemental_damage`<br>浮游四方的灵云·元素伤害加成 | buffs | 常驻 | 全元素伤害加成按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/skyward_atlas/mechanics.py) |
| `weapon:skywardatlas.cloud`<br>浮游四方的灵云·高天流云 | battle | 装备者在场时普通攻击命中，50% 概率触发，冷却 30 秒 | 锁定触发时面板，在 15 秒内每 147 帧发射一次并经 10 帧命中（共 6 次），造成按精炼提升攻击力的物理伤害 | [resolved](../../src/gi_simulator/equipment/weapons/skyward_atlas/battle.py) |

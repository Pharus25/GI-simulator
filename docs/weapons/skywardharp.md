# weapon:skywardharp 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:skywardharp.crit_damage`<br>回响长天的诗歌·暴击伤害 | buffs | 常驻 | 暴击伤害按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/skyward_harp/mechanics.py) |
| `weapon:skywardharp.proc`<br>回响长天的诗歌·物理伤害 | battle | 装备者在场时攻击命中敌人，按精炼概率触发，冷却按精炼 4～2 秒 | 一帧后在小范围内造成 125% 攻击力的物理伤害 | [resolved](../../src/gi_simulator/equipment/weapons/skyward_harp/battle.py) |

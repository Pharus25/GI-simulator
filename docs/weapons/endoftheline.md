# weapon:endoftheline 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:endoftheline.cast`<br>网破·沿洄 | on_cast | 装备者在前台施放元素战技，且不在 12 秒（720 帧）触发冷却中 | 获得「沿洄」15 秒（900 帧），进入 12 秒冷却，清除伤害间隔并重置触发次数 | [on_skill_cast](../../src/gi_simulator/equipment/weapons/end_of_the_line/mechanics.py) |
| `weapon:endoftheline.proc`<br>网破·范围伤害 | on_hit / on_reaction_damage | 「沿洄」生效中，装备者在前台攻击命中敌人（含反应伤害），且不在 2 秒（120 帧）伤害间隔中 | 锁定触发帧面板，1 帧后造成 80%/100%/120%/140%/160% 攻击力的物理范围伤害（无附着）；累计 3 次后移除「沿洄」，否则进入 2 秒伤害间隔 | [trigger_flowrider](../../src/gi_simulator/equipment/weapons/end_of_the_line/mechanics.py) |

# character:ganyu 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:ganyu.frostflake`<br>霜华矢 | action | 二段蓄力重击 | 霜华矢命中伤害，之后霜华绽发再造成一次冰元素范围伤害 | [build_effects](../../src/gi_simulator/skills/ganyu/mechanics.py) |
| `character:ganyu.skill`<br>山泽麟迹 | action | 施放元素战技 | 冰莲出现与绽放各造成一次冰元素伤害（嘲讽与耐久不模拟） | [build_effects](../../src/gi_simulator/skills/ganyu/mechanics.py) |
| `character:ganyu.burst`<br>降众天华 | periodic | 施放元素爆发 | 冰灵珠持续降下冰棱造成冰元素伤害；单目标命中规则见 definition | [shard_tick](../../src/gi_simulator/skills/ganyu/mechanics.py) |
| `character:ganyu.a1`<br>唯此一心 | before_hit | 突破一，霜华矢发射后 5 秒内再次发射 | 霜华矢与霜华绽发暴击率提高 20% | [apply_hit_modifiers](../../src/gi_simulator/skills/ganyu/mechanics.py) |
| `character:ganyu.a4`<br>天地交泰 | periodic | 突破四，每枚冰棱落下时 | 当时的场上角色冰元素伤害加成提高 20%，持续 1 秒（gcsim） | [shard_tick](../../src/gi_simulator/skills/ganyu/mechanics.py) |
| `character:ganyu.c1`<br>饮露 | after_hit | 一命，霜华矢或霜华绽发命中 | 敌人冰元素抗性降低 15%（6 秒），每次重击为甘雨恢复 2 点能量 | [after_hit](../../src/gi_simulator/skills/ganyu/mechanics.py) |
| `character:ganyu.c2`<br>获麟 | battle | 二命 | 山泽麟迹可使用次数 +1 | [charges](../../src/gi_simulator/skills/ganyu/battle.py) |
| `character:ganyu.c4`<br>西狩 | buffs | 四命，冰灵珠领域内的敌人 | 受到的伤害提高 5%，每 3 秒再提高 5%，至多 25%；离开领域后保留 3 秒 | [collect_buffs](../../src/gi_simulator/skills/ganyu/mechanics.py) |
| `character:ganyu.c6`<br>履虫 | action | 六命，施放山泽麟迹后 30 秒内的第一次霜华矢 | 无需蓄力（按帧战斗中前摇缩短 83 帧） | [build_effects](../../src/gi_simulator/skills/ganyu/mechanics.py) |
| `character:ganyu.expire`<br>甘雨状态到期 | expiry | 唯此一心、降众天华、四命或六命窗口结束 | 清除对应状态 | [expire_ganyu](../../src/gi_simulator/skills/ganyu/mechanics.py) |
| `character:ganyu.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/ganyu/definition.py) |

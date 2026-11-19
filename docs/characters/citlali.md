# character:citlali 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:citlali.itzpapa`<br>伊兹帕帕与夜魂加持 | action | 施放元素战技 | 获得二十四点夜魂值并进入二十秒夜魂加持；展开按元素精通计算的白曜护盾并发出护盾事件 | [summon_itzpapa](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.opal_fire`<br>白燧状态 | action / on_event | 夜魂加持期间夜魂值达到五十点（六命始终满足） | 进入白燧，持续消耗夜魂值并卷起霜陨风暴；夜魂值耗尽时结束（六命不结束） | [update_opal_fire](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.nightsoul_drain`<br>白燧夜魂值消耗 | battle | 白燧状态期间，调用方推进时间或按帧战斗每六帧 | 每秒消耗八点夜魂值；六命时消耗的点数转为秘律之数 | [drain_points](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.frostfall`<br>霜陨风暴 | action | 白燧状态，调用方执行或按帧战斗每五十九帧 | 按施放战技时的等级造成冰元素战技伤害 | [build_effects](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.burst_nightsoul`<br>诸曜饬令夜魂值 | after_hit | 冰风暴或宿灵之髑命中 | 冰风暴恢复二十四点、每个宿灵之髑恢复三点夜魂值；冰风暴命中后安排宿灵之髑 | [after_own_hit](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.blessing_expire`<br>伊兹帕帕退场 | expiry | 夜魂加持持续时间结束 | 结束夜魂加持与白燧，移除星刃与秘律之数 | [expire_citlali](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.shield_expire`<br>白曜护盾到期 | expiry | 护盾持续时间结束 | 护盾失效；不模拟护盾吸收与破盾 | [expire_citlali](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.a1_shred`<br>五重天的寒雨 | on_event | 突破一，伊兹帕帕存在期间队伍触发冻结或融化 | 敌人火与水抗性降低百分之二十，持续十二秒；二命再降低百分之二十 | [on_reaction](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.a1_nightsoul`<br>五重天的寒雨·夜魂值 | on_event | 同上，且八秒内未通过此方式恢复 | 恢复十六点夜魂值 | [on_reaction](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.a4_damage`<br>白燧蝶的星衣·增伤 | before_hit | 突破四，霜陨风暴或冰风暴命中 | 分别追加元素精通百分之九十与百分之一千二百的基础伤害 | [apply_a4](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.a4_nightsoul`<br>白燧蝶的星衣·夜魂值 | on_event | 突破四，队伍触发夜魂迸发事件 | 恢复四点夜魂值 | [on_nightsoul_burst](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.c1_blades`<br>星刃 | action / on_event | 一命施放战技获得十层；夜魂加持期间队伍冻结或融化时追加三层（每八秒一次） | 星刃层数刷新或增加，伊兹帕帕退场时移除 | [on_reaction](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.c1_consume`<br>星刃增伤 | before_hit | 其他当前场上角色的普攻、重击、下落、战技或爆发造成伤害，且有星刃 | 消耗一层，追加茜特菈莉元素精通百分之二百的基础伤害 | [apply_blade](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.c2_mastery`<br>吞心者的巡行 | buffs | 二命；其他角色需为当前场上角色且处于护盾或伊兹帕帕跟随下 | 茜特菈莉元素精通提高一百二十五点，其他角色提高二百五十点 | [collect_buffs](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.c4_skull`<br>宿灵之髑·黑星 | after_hit | 四命，霜陨风暴命中且八秒内未召唤 | 恢复十六点夜魂值与八点元素能量，稍后造成元素精通百分之一千八百的冰元素伤害 | [after_own_hit](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.c6_stacks`<br>秘律之数 | action / buffs | 六命施放战技消耗全部夜魂值，白燧期间持续消耗 | 每点使全队火水伤害加成提高百分之一点五，茜特菈莉伤害提高百分之二点五，至多四十点 | [collect_buffs](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.nightsoul_status`<br>夜魂加持状态 | statuses | 伊兹帕帕存在 | 茜特菈莉触发的反应事件标记为夜魂加持状态下触发 | [statuses](../../src/gi_simulator/skills/citlali/mechanics.py) |
| `character:citlali.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/citlali/definition.py) |

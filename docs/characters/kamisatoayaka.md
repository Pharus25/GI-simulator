# character:kamisatoayaka 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:kamisatoayaka.senho`<br>神里流·霰步 | action | 施展霰步（按帧战斗中神里绫华的冲刺） | 结束时对周围敌人施加冰元素附着（不造成伤害），并获得五秒冰元素附魔 | [start_infusion](../../src/gi_simulator/skills/ayaka/mechanics.py) |
| `character:kamisatoayaka.infusion`<br>霰步冰元素附魔 | action | 附魔持续期间进行普通攻击、重击或下落攻击 | 物理伤害转为冰元素伤害 | [infuse](../../src/gi_simulator/skills/ayaka/mechanics.py) |
| `character:kamisatoayaka.a1`<br>天罪国罪镇词 | action | 突破一，施放神里流·冰华 | 六秒内普通攻击与重击造成的伤害提升百分之三十 | [grant_a1](../../src/gi_simulator/skills/ayaka/mechanics.py) |
| `character:kamisatoayaka.a4`<br>寒天宣命祝词 | after_hit | 突破四，霰步结束时释放的寒冰命中敌人 | 获得百分之十八冰元素伤害加成，持续十秒（不模拟体力恢复） | [apply_a4](../../src/gi_simulator/skills/ayaka/mechanics.py) |
| `character:kamisatoayaka.frostflake`<br>霜见雪关扉 | action | 施放元素爆发 | 霜见雪关扉持续切割十九次，结束时绽放；按帧战斗在开始切割时锁定面板 | [open_frostflake](../../src/gi_simulator/skills/ayaka/mechanics.py) |
| `character:kamisatoayaka.c1`<br>霜杀墨染樱 | battle | 一命，按帧战斗中普通攻击或重击造成冰元素伤害 | 百分之五十几率使神里流·冰华冷却缩减零点三秒，成功后零点一秒内不再触发 | [resolved](../../src/gi_simulator/skills/ayaka/battle.py) |
| `character:kamisatoayaka.c2`<br>三重雪关扉 | action / before_hit | 二命，霜见雪关扉每次切割与绽放 | 两股较小的霜见雪关扉各造成原本百分之二十的伤害 | [scale_c2](../../src/gi_simulator/skills/ayaka/mechanics.py) |
| `character:kamisatoayaka.c4`<br>盈缺流返 | action | 四命，霜见雪关扉造成伤害 | 敌人防御力降低百分之三十，持续六秒（在该次伤害之后生效） | [frostflake_damages](../../src/gi_simulator/skills/ayaka/mechanics.py) |
| `character:kamisatoayaka.c6`<br>间水月 | buffs / after_hit | 六命，持有薄冰舞踏时重击 | 重击伤害提高百分之二百九十八；重击命中零点五秒后清除，十秒后再次获得 | [apply_c6](../../src/gi_simulator/skills/ayaka/mechanics.py) |
| `character:kamisatoayaka.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/ayaka/definition.py) |

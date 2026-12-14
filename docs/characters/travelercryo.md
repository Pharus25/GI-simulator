# character:travelercryo 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:travelercryo.stellar_enable`<br>星耀祝礼·幻变冰镜 | reaction_capabilities | 旅行者（冰）在队伍中 | 队伍的超导/冰扩散转为星超导/星扩散 | [reaction_capabilities](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.stellar_base`<br>星烁基础伤害提升 | prepare_reaction_damage | 队伍角色造成星超导或星扩散伤害 | 基于旅行者攻击力，每 100 点提升 0.35% 基础伤害，至多 7% | [prepare_reaction_damage](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.skill`<br>冰雾剑 | action | 施放元素战技 | 造成冰元素伤害并凝结栗烈寒星（12 秒，四命延长 25%）；冰晶命中积攒寒辉（至多 8 层；脱战 30 秒清除仅作说明） | [build_effects](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.burst`<br>聚冰成锋 | action | 施放元素爆发 | 第 36 帧生成投矛并消耗全部寒辉提高倍率（满 8 层由 3 段增至 5 段）；辉映时改为直接星超导/星扩散伤害 | [build_effects](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.a1`<br>自锐的凛冰 | before_hit | 突破一，处于辉映·星超导且栗烈寒星在场 | 普通攻击、重击、下落攻击转为无法覆盖的冰元素伤害，倍率 +80% 攻击力 | [apply_hit_modifiers](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.a4`<br>通明的冽冰 | buffs | 突破四 | 基于自身攻击力提升元素精通（8%，至多 160 点，Extra 属性） | [collect_buffs](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.c1`<br>渐肃的凝冰 | on_reaction_damage | 一命，旅行者造成星烁反应伤害，0.5 秒限频 | 恢复 5 点元素能量 | [on_reaction_damage](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.c2`<br>嗡鸣的陨冰 | after_hit / buffs / on_reaction_damage | 二命，冰晶命中敌人 | 当前场上角色元素精通 +60（5 秒），触发星烁反应或造成星烁伤害后升为 +120 | [after_own_hit](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.c4`<br>不化的顽冰 | action | 四命，施放元素战技 | 栗烈寒星持续时间延长 25% | [build_effects](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.c6`<br>肃杀的熙冰 | action / prepare_reaction_damage | 六命，生成投矛消耗寒辉 | 每层使队伍其他角色星烁反应伤害提升 5%（至多 40%），持续 15 秒 | [prepare_reaction_damage](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.true_moon`<br>重击·真月 | on_reaction_damage / action | 全队造成星烁伤害每 2 秒叠 1 层冰点（上限 3）；3 层且寒星在场时重击（15 秒冷却） | 消耗全部冰点，重击转为冰/星烁伤害（倍率 +140% 攻击力，+2 寒辉，不吃突破一） | [build_effects](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.expire`<br>状态到期 | expiry | 栗烈寒星、限频或命座增益到期 | 清除或重置对应状态 | [expire_traveler_cryo](../../src/gi_simulator/skills/traveler_cryo/mechanics.py) |
| `character:travelercryo.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座或队伍天赋加成 | 爆发在 3 命提升 3 级；战技在 5 命提升 3 级；总等级封顶 15 | [talent_level](../../src/gi_simulator/skills/traveler_cryo/definition.py) |

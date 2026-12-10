# character:illuga 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:illuga.lunar_moonsign`<br>月兆祝赐·凌冬不凋 | reaction_capabilities | 叶洛亚在队伍中 | 叶洛亚计为月兆角色，队伍月兆提升一级；不开启月反应 | [reaction_capabilities](../../src/gi_simulator/skills/illuga/mechanics.py) |
| `character:illuga.skill`<br>衔莺破晓 | action / before_hit | 点按或长按元素战技 | 基于元素精通与防御力的岩元素战技伤害 | [apply_hit_modifiers](../../src/gi_simulator/skills/illuga/mechanics.py) |
| `character:illuga.burst`<br>鉴照无影 | action | 施放元素爆发 | 基于元素精通与防御力的岩元素爆发伤害；获得 20 秒魇夜的莺歌与 21 层夜莺之歌（场上每个岩元素创造物额外 5 层，每次爆发至多 15 层；月结晶的月笼计为 3 个），重置二命计数 | [start_song](../../src/gi_simulator/skills/illuga/mechanics.py) |
| `character:illuga.moondrift`<br>月笼与夜莺之歌 | on_reaction_state | 魇夜的莺歌期间，月结晶反应形成新的月笼（gcsim 一次生成 3 个岩元素创造物） | 额外获得 15 层夜莺之歌（与施放时的额外层数共用每次爆发 15 层的上限） | [reaction_state](../../src/gi_simulator/skills/illuga/mechanics.py) |
| `character:illuga.song`<br>夜莺之歌 | before_hit | 魇夜的莺歌期间，当前场上角色的普攻、重击、下落攻击、元素战技或元素爆发造成岩元素伤害，或造成直接月结晶伤害 | 消耗 1 层，伤害提升叶洛亚元素精通的一定比例（直接月结晶使用更高的比例）；层数耗尽时效果解除 | [apply_song](../../src/gi_simulator/skills/illuga/mechanics.py) |
| `character:illuga.a1`<br>铸灯者的盟约 | action / before_hit / prepare_reaction_damage / buffs | 突破一；施放元素战技或元素爆发后 20 秒内，队伍中的其他角色 | 岩元素伤害（含月结晶）暴击率提升 5%、暴击伤害提升 10%；月兆·满辉时元素精通提升 50 点（六命强化） | [apply_oath](../../src/gi_simulator/skills/illuga/mechanics.py) |
| `character:illuga.a4`<br>狩魔者的黄昏 | before_hit | 突破四；队伍中有 1/2/3 名水元素或岩元素角色 | 夜莺之歌追加叶洛亚元素精通 7%/14%/24% 的伤害，直接月结晶为 48%/96%/160% | [song_ratio](../../src/gi_simulator/skills/illuga/mechanics.py) |
| `character:illuga.c1`<br>告警之雉 | battle adapter | 一命；叶洛亚在场上时自身触发结晶或月结晶，15 秒一次 | 恢复 12 点元素能量 | [battle_adapter](../../src/gi_simulator/skills/illuga/battle.py) |
| `character:illuga.c2`<br>噬枝之麋 | before_hit / followup | 二命；魇夜的莺歌期间每消耗 7 层夜莺之歌 | 阿咚造成一次基于 400% 元素精通与 200% 防御力的岩元素爆发伤害 | [apply_song](../../src/gi_simulator/skills/illuga/mechanics.py) |
| `character:illuga.c4`<br>逐日之狼 | buffs | 四命；魇夜的莺歌期间，当前场上角色 | 防御力提升 200 点 | [collect_buffs](../../src/gi_simulator/skills/illuga/mechanics.py) |
| `character:illuga.c6`<br>魇夜之莺 | buffs / before_hit | 六命，执灯之誓 | 暴击率与暴击伤害提升变为 10% / 30%，满辉时元素精通提升变为 80 点 | [oath_values](../../src/gi_simulator/skills/illuga/mechanics.py) |
| `character:illuga.expire`<br>叶洛亚状态到期 | expiry | 魇夜的莺歌或执灯之誓持续时间结束 | 清除对应状态 | [expire_illuga](../../src/gi_simulator/skills/illuga/mechanics.py) |
| `character:illuga.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/illuga/definition.py) |

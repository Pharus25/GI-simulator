# character:lauma 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:lauma.lunar_enable`<br>月兆祝赐·千籁恩宠 | reaction_capabilities | 菈乌玛在队伍中 | 队伍的绽放转为月绽放；菈乌玛计为月兆角色，队伍月兆提升一级 | [reaction_capabilities](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.lunar_base`<br>月绽放基础伤害提升 | prepare_reaction_damage | 队伍角色造成月绽放伤害 | 基于菈乌玛元素精通，每点提升 0.0175% 基础伤害，至多 14% | [prepare_reaction_damage](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.skill`<br>圣言述咏·终宵永眠 | action | 点按，或拥有草露时长按（消耗至多 3 枚草露） | 草元素战技伤害；长按另造成按消耗草露数计算的直接月绽放伤害并获得等量月咏；展开霜林圣域 | [build_effects](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.sanctuary`<br>霜林圣域 | periodic / before_hit | 施放元素战技后 15 秒内 | 每 117 帧造成攻击力与元素精通计算的草元素战技伤害 | [apply_hit_modifiers](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.shred`<br>霜林圣域·减抗 | after_hit | 元素战技或霜林圣域命中 | 敌人草元素与水元素抗性降低，持续 10 秒 | [after_own_hit](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.pale_hymn`<br>苍色祷歌 | prepare_reaction_damage | 队伍角色造成绽放、超绽放、烈绽放或月绽放伤害，且菈乌玛持有苍色祷歌 | 消耗一层（六命圣域月绽放不消耗），按菈乌玛元素精通提升该次伤害 | [prepare_reaction_damage](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.moon_song`<br>月咏 | action | 施放爆发时持有月咏，或爆发后 15 秒内获得月咏（每次爆发一次） | 消耗全部月咏，每层获得 6 层苍色祷歌 | [convert_moon_song](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.burst`<br>圣言述咏·众心为月 | action | 施放元素爆发 | 获得 18 层苍色祷歌（每层独立持续 15 秒） | [build_effects](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.a1`<br>奉向霜夜的明光 | prepare_reaction_damage | 突破一，施放元素战技后 20 秒内 | 月兆·初辉：绽放、超绽放、烈绽放可暴击（暴击率 15%、暴击伤害 100%）；满辉：月绽放暴击率 +10%、暴伤 +20% | [prepare_reaction_damage](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.a4`<br>奉向甘泉的沐濯 | buffs | 突破四 | 元素战技伤害提升，每点元素精通 0.04%，至多 32% | [collect_buffs](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.c1`<br>生之纺线 | action | 一命，施放战技或爆发后 20 秒内，队伍触发月绽放，1.9 秒一次 | 为当前场上角色恢复菈乌玛元素精通 500% 的生命值 | [build_effects](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.c2`<br>「纺出那终北的告诫与述说」 | prepare_reaction_damage | 二命 | 苍色祷歌额外提升（绽放类精通 500%、月绽放精通 400%）；满辉时月绽放伤害提升 40% | [prepare_reaction_damage](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.c4`<br>「汝、切莫贪恋巨熊的权柄」 | after_hit | 四命，霜林圣域命中，5 秒一次 | 恢复 4 点元素能量 | [after_own_hit](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.c6`<br>「我愿将这血与泪奉予月明」 | after_hit / action / prepare_reaction_damage | 六命：霜林圣域命中（每次圣域至多 8 次）；持有苍色祷歌时普通攻击 | 圣域追加元素精通 185% 的直接月绽放并获得 2 层苍色祷歌；普攻消耗一层转为元素精通 150% 的直接月绽放；满辉时月绽放擢升 25% | [after_own_hit](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.expire`<br>菈乌玛状态到期 | expiry | 霜林圣域、月咏、苍色祷歌、爆发窗口、突破一或一命窗口、限频结束 | 清除对应状态 | [expire_lauma](../../src/gi_simulator/skills/lauma/mechanics.py) |
| `character:lauma.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/lauma/definition.py) |

# character:varka 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:varka.mode`<br>狂飙突进 | action | 点按元素战技 | 风元素伤害，进入十二秒狂飙突进；四风将起两次可用次数全部进入冷却；退场时结束 | [enter_mode](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.storm_attacks`<br>狂飙突进·普攻与重击 | action | 处于狂飙突进 | 普攻与重击改用狂飙突进倍率，双剑分别造成转化元素（无则物理）与风元素伤害；不可下落攻击 | [build_effects](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.four_winds`<br>四风将起 | action | 狂飙突进中、队伍有火水雷冰角色且有可用次数 | 战技改为四风将起；重击改为不耗体力的苍噬；各消耗一次可用次数（十一秒依次恢复） | [use_four_winds](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.cd_reduction`<br>四风将起冷却缩短 | action | 狂飙突进中的普攻（gcsim） | 每一下命中缩短当前恢复 0.5 秒（魔导·秘仪时 1 秒），每次狂飙突进至多 15 次 | [reduce_recovery](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.burst`<br>我即朔风 | action | 施放元素爆发 | 两段伤害，第一段按优先级转为转化元素；延长狂飙突进 2.3 秒（gcsim） | [build_effects](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.a1`<br>晓风的行军 | buffs / before_hit | 突破一；队伍有火水雷冰角色（伤害加成） | 每 1000 攻击力风与转化元素伤害加成 +10%（至多 25%）；按队伍构成狂飙突进的攻击造成 140% / 220% 伤害 | [apply_hit_modifiers](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.a4`<br>风帜的先引 | on_event / before_hit | 突破四，队伍中角色触发扩散或星扩散（每名角色 1 秒一次） | 苍牙之誓：普攻、重击、苍噬、四风将起伤害每层 +7.5%，8 秒，至多 4 层 | [on_swirl](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.c1`<br>「来吧，朋友，让我们在月下共舞」 | action / before_hit | 一命，进入狂飙突进 | 额外获得一次四风将起；歌中的佳酿使下一次四风将起或苍噬造成 200% 伤害 | [apply_hit_modifiers](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.c2`<br>「待天光破晓，我们便要踏上征途」 | action | 二命，施放四风将起或苍噬 | 额外造成 800% 攻击力风元素伤害 | [use_four_winds](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.c4`<br>「因为无人能夺去我们歌唱的自由」 | on_event | 四命，法尔伽触发扩散或星扩散 | 全队风元素与参与元素伤害加成 +20%，10 秒 | [on_swirl](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.c6`<br>「我心爱的蒙德呀，依然屹立如初」 | action / buffs | 六命 | 四风将起后三秒内一次免费苍噬，苍噬后三秒内一次免费四风将起（免费的不再触发）；每层苍牙之誓暴击伤害 +20% | [use_four_winds](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.expire`<br>法尔伽状态到期 | expiry | 狂飙突进、苍牙之誓、六命窗口或每名角色的叠层间隔结束 | 清除对应状态 | [expire_varka](../../src/gi_simulator/skills/varka/mechanics.py) |
| `character:varka.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/varka/definition.py) |

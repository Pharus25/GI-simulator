# character:zibai 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:zibai.lunar_enable`<br>月兆祝赐·浮明若流 | reaction_capabilities | 兹白在队伍中 | 队伍的水元素结晶转为月结晶；兹白计为月兆角色，队伍月兆提升一级 | [reaction_capabilities](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.lunar_base`<br>月结晶基础伤害提升 | prepare_reaction_damage | 队伍角色造成月结晶伤害（含直接月结晶） | 基于兹白防御力，每 100 点提升 0.7% 基础伤害，至多 14% | [prepare_reaction_damage](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.phase_shift`<br>月转时隙 | action / resolve_action | 施放元素战技天地忽然身 | 15 秒内普攻与重击转为按战技等级、基于防御力的岩元素伤害，元素战技替换为灵驹飞踏；离场或灵驹飞踏用尽时结束 | [enter_phase](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.radiance`<br>时隙浮光 | battle adapter | 处于月转时隙：每秒、模式普攻命中（0.5 秒一次）、队伍触发月结晶（4 秒一次，施放灵驹飞踏重置） | 分别获得 10 / 5 / 35 点时隙浮光，至多 100 点 | [add_radiance](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.gleam_extra`<br>月转时隙·月兆·满辉 | action | 处于月转时隙，队伍月兆为满辉，普攻第四段 | 额外造成一次直接月结晶伤害（1U 岩元素附着） | [build_effects](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.stride`<br>灵驹飞踏 | action | 月转时隙中施放元素战技，需要至少 70 点时隙浮光 | 消耗 70 点时隙浮光，造成岩元素战技伤害与一次直接月结晶伤害；施放次数达到上限时模式结束 | [stride](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.burst`<br>三垣威仪法 | action | 施放元素爆发 | 岩元素爆发伤害与一次直接月结晶伤害；处于月转时隙时模式延长 1.7 秒 | [build_effects](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.a1`<br>月下素娥降仙 | action / on_reaction_state / before_hit | 突破一；施放天地忽然身或队伍触发月笼谐奏后 4 秒内 | 灵驹飞踏第二段伤害提升兹白防御力的 60%（二命且满辉时为 550%） | [apply_hit_modifiers](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.a4`<br>叠嶂峦岫出云 | buffs | 突破四 | 每名其他岩元素角色使防御力提升 15%，每名其他水元素角色使元素精通提升 60 点 | [collect_buffs](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.c1`<br>出勃然而入寥然 | action / before_hit | 一命 | 施放天地忽然身后获得 100 点时隙浮光，灵驹飞踏至多 5 次；每次进入模式后首次灵驹飞踏的第二段月结晶伤害提升 220% | [apply_hit_modifiers](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.c2`<br>化于生而死于尸 | prepare_reaction_damage | 二命，处于月转时隙 | 队伍角色的月结晶伤害提升 30%；满辉时强化突破一 | [prepare_reaction_damage](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.c4`<br>魂魄往而身从之 | after_hit / before_hit / keep_combo | 四命，处于月转时隙 | 普攻段数不会重置；灵驹飞踏命中后获得月涣华，下一次普攻第四段额外伤害变为原本的 250% | [after_own_hit](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.c6`<br>天地忽如一远行 | action / prepare_reaction_damage | 六命，处于月转时隙 | 时隙浮光获取效率提升 50%；灵驹飞踏消耗全部时隙浮光，超过 70 点的部分每点使本次与 3 秒内兹白的月结晶伤害擢升 1.6% | [prepare_reaction_damage](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.expire`<br>兹白状态到期 | expiry | 月转时隙、太阴降、月涣华、六命擢升结束；或兹白离场 | 清除对应状态 | [expire_zibai](../../src/gi_simulator/skills/zibai/mechanics.py) |
| `character:zibai.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/zibai/definition.py) |

# character:tartaglia 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:tartaglia.melee`<br>魔王武装·狂澜 | action / battle | 远程状态施放元素战技 | 造成水元素伤害并进入近战状态 30 秒：普攻与重击转为水元素斩击（倍率来自战技）；再次施放、30 秒到期或退场时回到远程状态，战技按近战持续时间进入冷却 | [enter_melee](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.riptide`<br>断流 | after_hit | 满蓄力瞄准射击（或近战状态下的瞄准射击）、魔弹一闪命中；突破四：近战普攻 / 重击暴击 | 对敌人施加断流 10 秒（突破一 18 秒），重复施加刷新持续时间 | [apply_riptide](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.flash`<br>断流·闪 | after_hit | 满蓄力瞄准射击命中处于断流的敌人（0.7 秒一次） | 造成三段水元素普通攻击伤害 | [after_hit](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.slash`<br>断流·斩 | after_hit | 近战状态的攻击命中处于断流的敌人（1.5 秒一次） | 造成一次水元素战技伤害 | [after_hit](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.blast`<br>断流·爆 | after_hit | 尽灭水光命中处于断流的敌人（断流·斩的间隔中不触发，gcsim 同） | 清除断流，造成一次水元素爆发伤害 | [after_hit](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.burst`<br>极恶技·尽灭闪 | action | 施放元素爆发 | 远程状态为魔弹一闪（施加断流，返还 20 点元素能量）；近战状态为尽灭水光（可引发断流·爆） | [build_effects](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.a1`<br>永无谢幕 | after_hit | 突破一 | 断流持续时间延长 8 秒 | [riptide_duration](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.a4`<br>水形剑 | after_hit | 突破四，近战状态的普攻与重击暴击 | 为命中的敌人施加断流（同一次命中即可引发断流·斩，gcsim 同） | [after_hit](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.passive`<br>诸武精通 | talent_bonus | 达达利亚在队伍中 | 队伍中所有角色（含达达利亚）的普通攻击天赋等级 +1 | [normal_level_bonuses](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.c1`<br>魔王武装·遏浪 | battle | 一命 | 魔王武装·狂澜的冷却时间降低 20% | [skill_cooldown_frames](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.c4`<br>深渊之灾·凝水盛放 | battle | 四命，敌人处于断流 | 每 4 秒（gcsim 3.9 秒）近战状态触发断流·斩，否则触发断流·闪；不受也不影响两者的触发间隔 | [build_effects](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.c6`<br>极恶技·天使灭尽 | battle | 六命，近战状态下施放尽灭水光 | 回到远程状态时清除魔王武装·狂澜的冷却时间 | [exit_melee](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.expire`<br>达达利亚状态到期 | expiry | 断流、断流·闪 / 斩间隔或近战状态到期 | 清除对应状态；近战状态到期时回到远程状态 | [expire_tartaglia](../../src/gi_simulator/skills/tartaglia/mechanics.py) |
| `character:tartaglia.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；普攻受诸武精通提升一级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/tartaglia/definition.py) |

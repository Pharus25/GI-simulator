# character:arlecchino 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:arlecchino.masque`<br>红死之宴 | before_hit / after_hit | 生命之契 ≥ 生命值上限的 30% | 普攻、重击与下落攻击转为无法被附魔覆盖的火元素伤害；普攻命中时追加攻击力 × 生命之契百分比 × 红死之宴提升的伤害，并消耗当前 7.5% 的生命之契（按帧战斗中每 0.03 秒至多一次，显式接口用 HitContext 确认） | [apply_hit_modifiers](../../src/gi_simulator/skills/arlecchino/mechanics.py) |
| `character:arlecchino.masque_cooldown`<br>红死之宴·冷却缩短 | battle | 按帧战斗中红死之宴普攻命中消耗生命之契（0.03 秒一次） | 万相化灰冷却缩短 0.8 秒 | [battle_adapter](../../src/gi_simulator/skills/arlecchino/battle.py) |
| `character:arlecchino.directive`<br>血偿勒令 | after_hit / periodic | 万相化灰的切斩命中敌人 | 施加血偿勒令 30 秒，每 5 秒造成一次火元素战技伤害（至多 2 次）；开始 35 秒内经由勒令至多赋予 145% 生命值上限的生命之契 | [apply_directive](../../src/gi_simulator/skills/arlecchino/mechanics.py) |
| `character:arlecchino.absorb`<br>血偿勒令·回收 | action | 重击或施放厄月将升时，敌人带有血偿勒令 | 清除勒令并赋予 65%（结：130%）生命值上限的生命之契（受上限限制） | [absorb_directive](../../src/gi_simulator/skills/arlecchino/mechanics.py) |
| `character:arlecchino.burst`<br>厄月将升 | action | 施放元素爆发 | 回收勒令后造成火元素伤害，清除万相化灰冷却，并恢复 150% 生命之契 + 150% 攻击力的生命值 | [build_effects](../../src/gi_simulator/skills/arlecchino/mechanics.py) |
| `character:arlecchino.a1`<br>唯苦痛可偿还 | expiry | 突破一，血偿勒令施加 5 秒后 | 升级为血偿勒令·结（回收时赋予 130% 生命之契）；击败敌人的效果不模拟 | [expire_in_place](../../src/gi_simulator/skills/arlecchino/mechanics.py) |
| `character:arlecchino.passive`<br>唯厄月可知晓 | buffs / healing | 战斗状态 | 获得 40% 火元素伤害加成；只能通过厄月将升恢复生命值（其他治疗无效，也不抵消生命之契） | [collect_buffs](../../src/gi_simulator/skills/arlecchino/mechanics.py) |
| `character:arlecchino.c1`<br>「所有的仇与债皆由我偿…」 | before_hit | 一命 | 红死之宴提升提高 100%（抗打断不模拟） | [apply_hit_modifiers](../../src/gi_simulator/skills/arlecchino/mechanics.py) |
| `character:arlecchino.c2`<br>「所有的赏与罚皆自我出…」 | battle | 二命（需突破一）：勒令施加即为结；回收结时（10 秒一次） | 唤出厄月血火，造成攻击力 900% 的火元素伤害（抗性提升不模拟） | [battle_adapter](../../src/gi_simulator/skills/arlecchino/battle.py) |
| `character:arlecchino.c4`<br>「此后，你们须相爱相护…」 | battle | 四命，成功回收血偿勒令（10 秒一次） | 厄月将升冷却缩短 2 秒，恢复 15 点元素能量 | [battle_adapter](../../src/gi_simulator/skills/arlecchino/battle.py) |
| `character:arlecchino.c6`<br>「自此以后，我们将共飨新生。」 | before_hit / buffs | 六命：厄月将升伤害；施放万相化灰后 20 秒（15 秒一次） | 爆发追加攻击力 × 生命之契百分比 × 700% 的伤害；普攻与爆发暴击率提升 10%、暴击伤害提升 70% | [apply_hit_modifiers](../../src/gi_simulator/skills/arlecchino/mechanics.py) |
| `character:arlecchino.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 普攻在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/arlecchino/definition.py) |

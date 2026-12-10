# character:sucrose 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:sucrose.skill`<br>风灵作成·陆叁零捌 | action | 施放元素战技 | 风元素伤害；一命两次可使用次数 | [build_effects](../../src/gi_simulator/skills/sucrose/mechanics.py) |
| `character:sucrose.field`<br>禁·风灵作成·柒伍同构贰型 | action | 施放元素爆发 | 大型风灵持续 6 秒（二命 8 秒）造成风元素持续伤害；元素转化后每次附加对应元素伤害 | [build_effects](../../src/gi_simulator/skills/sucrose/mechanics.py) |
| `character:sucrose.absorb`<br>元素转化 | battle / explicit | 大型风灵存在期间接触火、水、雷、冰元素（每次施放一次） | 记录吸收的元素；按帧战斗按敌人当前附着检查，显式接口由调用方确认 | [absorb_element](../../src/gi_simulator/skills/sucrose/mechanics.py) |
| `character:sucrose.a1`<br>触媒置换术 | on_event | 突破一，砂糖触发扩散或星扩散 | 队伍中对应元素的角色（不含砂糖）元素精通 +50，8 秒 | [on_swirl](../../src/gi_simulator/skills/sucrose/mechanics.py) |
| `character:sucrose.a4`<br>小小的慧风 | after_hit | 突破四，元素战技或元素爆发命中敌人 | 其他队员获得砂糖元素精通 20% 的元素精通，8 秒（命中时取值） | [after_own_hit](../../src/gi_simulator/skills/sucrose/mechanics.py) |
| `character:sucrose.c4`<br>炼金的偏执 | battle | 四命，普攻或重击累计命中 7 次（每 0.1 秒至多计数一次） | 元素战技冷却随机缩短 1～7 秒（按帧战斗） | [battle_adapter](../../src/gi_simulator/skills/sucrose/battle.py) |
| `character:sucrose.c6`<br>混元熵增论 | buffs | 六命，大型风灵发生元素转化 | 技能持续期间全队对应元素伤害加成 +20% | [collect_buffs](../../src/gi_simulator/skills/sucrose/mechanics.py) |
| `character:sucrose.rite`<br>魔导·秘仪 | action | 队伍至少两名魔女会成员（gcsim） | 施放战技：全队普攻、重击、下落、战技、爆发伤害 +5.71% 15 秒；施放爆发：魔女会成员 +7.14% 20 秒；六命魔女会成员另 +8.57% | [rite_effects](../../src/gi_simulator/skills/sucrose/mechanics.py) |
| `character:sucrose.expire`<br>砂糖状态到期 | expiry | 大型风灵结束 | 清除领域与吸收的元素 | [expire_sucrose](../../src/gi_simulator/skills/sucrose/mechanics.py) |
| `character:sucrose.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/sucrose/definition.py) |

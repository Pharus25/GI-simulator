# character:zhongli 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:zhongli.stele`<br>岩脊 | action / periodic | 点按或长按地心（长按在岩脊未达上限时） | 造成岩元素伤害并创造岩脊，岩脊间歇进行原岩共鸣（锁面板）；场上每个其他岩元素创造物各再造成一次共鸣伤害（钟离的岩脊之间不共鸣，gcsim；不模拟站位，视为都在范围内） | [build_effects](../../src/gi_simulator/skills/zhongli/mechanics.py) |
| `character:zhongli.shield`<br>玉璋护盾 | action | 长按地心（二命：天星） | 岩元素护盾（按帧战斗中受击时吸收伤害）；附近敌人全元素与物理抗性降低 20%，护盾被击破后最后一次减抗保留 60 帧 | [jade_shield](../../src/gi_simulator/skills/zhongli/mechanics.py) |
| `character:zhongli.burst`<br>天星 | action | 施放元素爆发 | 造成 4U 岩元素伤害（石化不模拟） | [build_effects](../../src/gi_simulator/skills/zhongli/mechanics.py) |
| `character:zhongli.a1`<br>悬岩宸断 | battle | 突破一，按帧战斗中玉璋护盾受到伤害 | 获得一层坚璧（至多五层）：受护盾庇护的角色护盾强效每层提升 5%，持续到玉璋护盾消失（被新的玉璋护盾覆盖时保留，gcsim） | [shield_damaged](../../src/gi_simulator/skills/zhongli/battle.py) |
| `character:zhongli.a4`<br>炊金馔玉 | before_hit | 突破四 | 普攻、重击、下落 +1.39%、地心 +1.9%、天星 +33% 生命值上限的伤害 | [apply_hit_modifiers](../../src/gi_simulator/skills/zhongli/mechanics.py) |
| `character:zhongli.c1`<br>岩者，六合引之为骨 | action | 一命 | 岩脊至多同时存在 2 个（两块岩脊之间不共鸣，gcsim） | [build_effects](../../src/gi_simulator/skills/zhongli/mechanics.py) |
| `character:zhongli.c2`<br>石者，八荒韫玉而明 | action | 二命，施放天星 | 为当前场上角色赋予玉璋护盾 | [jade_shield](../../src/gi_simulator/skills/zhongli/mechanics.py) |
| `character:zhongli.c6`<br>金玉，礼予天地四方 | battle | 六命，按帧战斗中玉璋护盾受到伤害 | 为当前场上角色恢复伤害 40% 的生命值，单次至多其生命值上限的 8% | [shield_damaged](../../src/gi_simulator/skills/zhongli/battle.py) |
| `character:zhongli.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/zhongli/definition.py) |

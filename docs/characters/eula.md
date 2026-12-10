# character:eula 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:eula.skill`<br>冰潮的涡旋（点按） | action / after_hit / battle adapter | 点按施放元素战技 | 第 16 帧进 4 秒冷却，第 20 帧造成 1U 冰元素战技伤害（钝击、无附着冷却）；命中获得 1 层冷酷之心（每层提高 30% 防御力，至多 2 层，持续 18 秒，0.3 秒内至多触发 1 次；抗打断不模拟）并产 1～2 个冰元素微粒（50% 几率 2 个） | [build_effects](../../src/gi_simulator/skills/eula/mechanics.py) |
| `character:eula.skill_hold`<br>冰潮的涡旋（长按） | action / after_hit / battle adapter | 长按施放元素战技 | 消耗所有冷酷之心；第 46 帧进 10 秒冷却（二命 4 秒），第 49 帧造成 1U 冰元素战技伤害（钝击、无附着冷却）并产 2～3 个冰元素微粒（50% 几率 3 个）；每消耗 1 层转化为 1 柄冰涡之剑（第 79 / 92 帧命中，1U 冰、标准附着冷却），冰涡之剑命中使敌人物理抗性与冰元素抗性降低（按战技等级 16%～25%，持续 7 秒） | [build_effects](../../src/gi_simulator/skills/eula/mechanics.py) |
| `character:eula.grimheart`<br>冷酷之心 | buffs | 优菈持有冷酷之心层数（1～2 层） | 每层使优菈的防御力提高 30%（至多 60%），持续 18 秒，重新获取时刷新持续时间；抗打断不模拟 | [collect_buffs](../../src/gi_simulator/skills/eula/mechanics.py) |
| `character:eula.burst`<br>凝浪之光剑 | action / after_hit / before_hit / battle adapter | 施放元素爆发 | 第 97 帧进 20 秒冷却、第 100 帧造成 2U 冰元素爆发伤害（钝击、无附着冷却）、第 107 帧扣 80 能量；第 117 帧开启光降之剑充能（显式接口施放时立即开启），优菈在场上以普通攻击、元素战技或元素爆发造成伤害时每 0.1 秒积蓄 1 层能量（至多 30 层）；第 565 帧或优菈退场时触发并于 35 帧后（正常第 600 帧）以实时面板引爆光降之剑，造成基础倍率与层数倍率之和的物理爆发伤害（钝击） | [build_effects](../../src/gi_simulator/skills/eula/mechanics.py) |
| `character:eula.a1`<br>潮卷冰削 | action / battle adapter | 突破一，长按冰潮的涡旋一次性消耗 2 层冷酷之心 | 第 108 帧引爆残缺光降之剑，造成等同于凝浪之光剑的光降之剑基础伤害 50% 的物理爆发伤害（钝击、计入爆发等级） | [build_effects](../../src/gi_simulator/skills/eula/mechanics.py) |
| `character:eula.a4`<br>战欲涌现 | action / battle adapter | 突破四，施放凝浪之光剑时 | 重置冰潮的涡旋冷却时间，并为优菈赋予 1 层冷酷之心（刷新 18 秒持续时间） | [build_effects](../../src/gi_simulator/skills/eula/mechanics.py) |
| `character:eula.c1`<br>光潮的幻象 | action | 一命，长按冰潮的涡旋消耗至少 1 层冷酷之心 | 优菈的物理伤害加成提高 30%，持续 6 秒，每消耗 1 层延长 6 秒（消耗 1 / 2 层持续 12 / 18 秒，至多 18 秒） | [build_effects](../../src/gi_simulator/skills/eula/mechanics.py) |
| `character:eula.c2`<br>海沫的少女 | battle adapter | 二命，长按施放冰潮的涡旋 | 长按冷却时间缩短至与点按相同（10 秒 → 4 秒） | [battle_adapter](../../src/gi_simulator/skills/eula/battle.py) |
| `character:eula.c4`<br>自卑者的逞强 | before_hit | 四命，光降之剑（含突破一残缺光降之剑）命中生命值低于 50% 的敌人（由 EulaState.c4_enemy_below_half 显式声明，默认关闭） | 造成的伤害提高 25% | [before_hit](../../src/gi_simulator/skills/eula/mechanics.py) |
| `character:eula.c6`<br>高贵者的义务 | action / after_hit / battle adapter | 六命，创造光降之剑及为其积蓄能量时 | 光降之剑立即获得 5 层能量；积蓄能量层数时有 50% 概率额外获得 1 层（按帧战斗按战斗随机数判定，显式接口由 EulaHitInputs.c6_extra_stack 确认） | [after_hit](../../src/gi_simulator/skills/eula/mechanics.py) |
| `character:eula.expire`<br>优菈状态到期 | expiry | 冷酷之心、冷酷之心获取间隔、光降之剑充能窗口或光降之剑叠层间隔到期 | 清除或复位对应状态 | [expire](../../src/gi_simulator/skills/eula/mechanics.py) |
| `character:eula.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成 | 爆发在 3 命提升三级；战技在 5 命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/eula/definition.py) |

# character:razor 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:razor.skill_press`<br>利爪与苍雷·点按与雷之印 | action / battle_adapter | 点按施放元素战技并命中敌人 | 造成 1U 雷元素战技伤害并积攒 1 个雷之印（至多 3 个，持续 18 秒并刷新），每个提高 20% 元素充能效率；非雷牙期间产 3 个雷元素微粒 | [build_effects](../../src/gi_simulator/skills/razor/mechanics.py) |
| `character:razor.skill_hold`<br>利爪与苍雷·长按清除雷之印 | action / battle_adapter | 长按施放元素战技 | 造成 1U 雷元素钝击战技伤害，清除所有雷之印并每个恢复 5 点元素能量；非雷牙期间命中产 4 个雷元素微粒 | [build_effects](../../src/gi_simulator/skills/razor/mechanics.py) |
| `character:razor.burst`<br>雷牙与雷狼协同攻击 | action / after_hit / battle_adapter | 施放元素爆发「雷牙」，持续 15 秒（退场立即解除，并按剩余持续时间比例返还至多 10 点能量；换算方式为默认值，gcsim 未实现返还） | 消耗全部雷之印每个恢复 5 点能量，第 32 帧造成 2U 雷元素钝击爆发伤害并唤出雷狼：提高普攻攻速（至多 40%）与 80% 雷抗、禁止重击，普攻命中后 1 帧雷狼协同造成普攻倍率 × 狼魂比例的 1U 雷元素爆发伤害（标准爆发 ICD） | [on_hit_effects](../../src/gi_simulator/skills/razor/mechanics.py) |
| `character:razor.a1`<br>觉醒（突破一） | battle_adapter / resolved | 突破等级 ≥ 1 | 「利爪与苍雷」冷却时间缩短 18%（点按 295 帧、长按 492 帧）；「雷牙」在第 32 帧重置「利爪与苍雷」冷却时间 | [adjust_timing](../../src/gi_simulator/skills/razor/battle.py) |
| `character:razor.a4`<br>饥饿（突破四） | buffs | 突破等级 ≥ 4 且当前元素能量低于 50%（40 点） | 元素充能效率提高 30% | [collect_buffs](../../src/gi_simulator/skills/razor/mechanics.py) |
| `character:razor.a0`<br>奔狼（固有天赋） | unsimulated | 雷泽在队伍中 | 队伍中自己角色的冲刺体力消耗降低 20%（引擎不模拟体力消耗，不参与战斗计算） | [build_effects](../../src/gi_simulator/skills/razor/mechanics.py) |
| `character:razor.c1`<br>狼性（一命） | on_particles | 解锁一命且雷泽在场上获得元素晶球或元素微粒 | 造成的伤害提高 10%，持续 8 秒（480 帧） | [on_particles](../../src/gi_simulator/skills/razor/battle.py) |
| `character:razor.c2`<br>压制（二命） | before_hit | 解锁二命且目标生命值低于 30%（由 RazorState.c2_enemy_below_30 显式声明） | 对目标的暴击率提高 10% | [before_hit_effects](../../src/gi_simulator/skills/razor/mechanics.py) |
| `character:razor.c4`<br>撕咬（四命） | after_hit | 解锁四命且点按「利爪与苍雷」命中敌人 | 敌人防御力降低 15%，持续 7 秒（420 帧） | [on_hit_effects](../../src/gi_simulator/skills/razor/mechanics.py) |
| `character:razor.c6`<br>天狼（六命） | after_hit / battle_adapter | 解锁六命且普通攻击命中敌人（每 10 秒 / 600 帧至多一次） | 1 帧后引发落雷造成 100% 攻击力的 1U 雷元素伤害（无附着冷却、无攻击类型）；不处于雷牙状态下命中敌人时积攒 1 个雷之印 | [on_hit_effects](../../src/gi_simulator/skills/razor/mechanics.py) |

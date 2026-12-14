# character:traveleranemo 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:traveleranemo.basic_attacks`<br>异邦铁风 | action | 施放普攻、重击或下落攻击 | 5 段普攻、2 段重击及下落攻击（空与荧动作帧与重击第 2 段倍率不同）；与普攻共用标准附着冷却 | [build_effects](../../src/gi_simulator/skills/traveler_anemo/mechanics.py) |
| `character:traveleranemo.skill`<br>风涡剑 | action / battle | 施放点按（skill）或长按战技（skill_hold，hold_ticks=1~6，默认 6） | 点按造成初始爆风伤害（5 秒冷却，命中产 2 球）；长按持续切割（前 2 次初始切割，第 3~6 次最大切割），结束时造成爆风（>=2 次为最大爆风、8 秒冷却、命中产 3 球且 33% 额外 1 球；1 次为初始爆风、5 秒冷却、产 2 球）；长按首段后 1 帧起每 18 帧检测元素转化（仅一次），转化后各切割与爆风额外造成 25% 主倍率的对应元素伤害 | [build_effects](../../src/gi_simulator/skills/traveler_anemo/mechanics.py) |
| `character:traveleranemo.burst`<br>风息激荡 | action / battle | 施放元素爆发，施放时锁定面板，第 94 帧起每 30 帧造成一次风伤（共 9 次） | 第 39 帧起每 18 帧检测元素转化（仅一次），转化后每次风伤同帧额外造成 2U、无附着冷却的对应元素附加伤害（沿用爆发锁面板） | [build_effects](../../src/gi_simulator/skills/traveler_anemo/mechanics.py) |
| `character:traveleranemo.a1`<br>裂空之风 | action / battle | 突破等级 >= 1 且施放第 5 段普通攻击 | 额外打出一道风刃（空 19 帧、荧 21 帧），造成 60% 攻击力的风元素普通攻击伤害（1U、无附着冷却） | [build_effects](../../src/gi_simulator/skills/traveler_anemo/mechanics.py) |
| `character:traveleranemo.a4`<br>复苏之风 | after_hit | 突破等级 >= 4 且用风涡剑击败敌人（每 5 秒至多触发一次） | 之后 5 秒内每秒恢复 2% 最大生命值；单目标按帧战斗模型不模拟敌人被击败，显式动作通过 enemy_defeated=True 触发 | [after_hit](../../src/gi_simulator/skills/traveler_anemo/mechanics.py) |
| `character:traveleranemo.c1`<br>回转的怒风 | action | 解锁一命 | 风涡剑可缓慢牵引周围 5 米内的敌人与物体；无伤害数值变化，单目标模型下不模拟 | [build_effects](../../src/gi_simulator/skills/traveler_anemo/mechanics.py) |
| `character:traveleranemo.c2`<br>革新的旋风 | buffs | 解锁二命 | 元素充能效率提升 16%（常驻面板属性） | [collect_buffs](../../src/gi_simulator/skills/traveler_anemo/mechanics.py) |
| `character:traveleranemo.c4`<br>眷护的和风 | action | 解锁四命，风涡剑持续期间 | 受到的伤害降低 10%；无对敌伤害影响，仅登记为机制说明 | [build_effects](../../src/gi_simulator/skills/traveler_anemo/mechanics.py) |
| `character:traveleranemo.c6`<br>纠缠的信风 | after_hit | 解锁六命且风息激荡命中敌人 | 使目标风元素抗性降低 20%（10 秒）；若发生元素转化，附加元素伤害命中时也使目标对应元素抗性降低 20%（10 秒，两者独立） | [after_hit](../../src/gi_simulator/skills/traveler_anemo/mechanics.py) |

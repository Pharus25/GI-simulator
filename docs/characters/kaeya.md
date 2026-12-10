# character:kaeya 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:kaeya.skill`<br>霜袭 | build_effects / resolved | 施放元素战技 | 造成 2U 冰元素战技伤害（无附着冷却），命中敌人产生 2 个（67% 概率 3 个）冰元素微粒 | [cast_skill](../../src/gi_simulator/skills/kaeya/mechanics.py) |
| `character:kaeya.a1`<br>冷血之剑（突破一） | after_hit | 角色突破等级 ≥ 1 且霜袭命中敌人 | 为凯亚恢复等同于攻击力 15% 的生命值 | [after_hit](../../src/gi_simulator/skills/kaeya/mechanics.py) |
| `character:kaeya.a4`<br>冰渊之心（突破四） | battle_adapter | 角色突破等级 ≥ 4 且霜袭命中后敌人处于冻结状态 | 额外产生 1 个冰元素微粒（单目标上限 1 个，一次霜袭至多 2 个） | [battle_adapter](../../src/gi_simulator/skills/kaeya/battle.py) |
| `character:kaeya.burst`<br>凛冽轮舞 | build_effects / battle_adapter | 施放元素爆发 | 召唤 3 枚（六命 4 枚）寒冰之棱围绕当前场上角色旋转，施放时锁定面板，第 53 帧起每 40 帧（六命 30 帧）造成 1U 冰元素爆发伤害（共 13 / 17 跳，标准附着冷却） | [cast_burst](../../src/gi_simulator/skills/kaeya/mechanics.py) |
| `character:kaeya.c1`<br>卓越的血脉（一命） | before_hit | 解锁一命，凯亚的普通攻击或重击命中受到冰元素或冻结影响的敌人 | 该次普通攻击或重击暴击率提高 15% | [before_hit](../../src/gi_simulator/skills/kaeya/mechanics.py) |
| `character:kaeya.c2`<br>无尽的霜舞（二命） | not_simulated | 凛冽轮舞持续时间内击败敌人（单目标不模拟） | 持续时间延长 2.5 秒至多 15 秒；单目标模型下敌人不会被击败，该效果不模拟 | [cast_burst](../../src/gi_simulator/skills/kaeya/mechanics.py) |
| `character:kaeya.c4`<br>极寒的轻吻（四命） | on_health_events | 解锁四命，凯亚受扣血后生命值低于 20% 且冷却就绪（60 秒一次） | 生成吸收量为生命值上限 30% 的冰元素护盾保护凯亚，持续 20 秒 | [on_health_events](../../src/gi_simulator/skills/kaeya/mechanics.py) |
| `character:kaeya.c6`<br>轮旋的冰凌（六命） | build_effects / battle_adapter | 解锁六命并施放凛冽轮舞 | 额外产生 1 枚寒冰之棱（共 4 枚，间隔 30 帧共 17 跳），并在消耗能量后第 52 帧返还 15 点元素能量 | [battle_adapter](../../src/gi_simulator/skills/kaeya/battle.py) |
| `character:kaeya.utility`<br>隐藏的实力（固有天赋） | not_simulated | 队伍中自己的角色冲刺（体力消耗类天赋不模拟） | 冲刺体力消耗降低 20%（战斗引擎不模拟体力消耗） | [build_effects](../../src/gi_simulator/skills/kaeya/mechanics.py) |

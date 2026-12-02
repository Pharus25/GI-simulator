# character:albedo 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:albedo.skill`<br>创生法·拟造阳华 | action / battle adapter | 施放元素战技 | 第 0 帧锁定面板，第 25 帧造成 1U 岩元素伤害（钝击、无附着冷却）并生成持续 30 秒的阳华（重置刹那之花 2 秒间隔），第 23 帧进入 4 秒冷却；长按调整位置与晶台升降不模拟 | [build_effects](../../src/gi_simulator/skills/albedo/mechanics.py) |
| `character:albedo.transient_blossom`<br>刹那之花 | on_party_damage / battle adapter | 阳华存在期间敌人受到非零伤害（不含阳华初始、爆发与生灭之花，每 2 秒至多一次） | 1 帧后以阳华第 0 帧锁定面板造成基于防御力的 1U 岩元素战技伤害（钝击、标准附着冷却）；命中时 67% 几率产 1 个岩元素微粒（1 秒冷却） | [on_party_damage](../../src/gi_simulator/skills/albedo/mechanics.py) |
| `character:albedo.burst`<br>诞生式·大地之潮 | action / battle adapter | 施放元素爆发 | 第 74 帧进 12 秒冷却、第 77 帧扣 40 能量、第 75 帧造成 1U 岩元素爆发伤害（钝击、与生灭之花共用附着冷却）；第 75 帧阳华存在时生成 7 朵生灭之花（第 145 帧起每 5 帧一朵，沿用阳华第 0 帧锁定面板；单目标第 1 朵必中，其余 6 朵各以 11/40 概率命中） | [build_effects](../../src/gi_simulator/skills/albedo/mechanics.py) |
| `character:albedo.a1`<br>白垩色的威压 | before_hit | 突破一，刹那之花命中生命值低于 50% 的敌人（由 AlbedoState.a1_enemy_below_half 显式声明，默认关闭） | 刹那之花造成的伤害提高 25% | [before_hit](../../src/gi_simulator/skills/albedo/mechanics.py) |
| `character:albedo.a4`<br>瓶中人的天慧 | action / battle adapter | 突破四，施放诞生式·大地之潮（按帧战斗于第 75 帧结算） | 队伍中所有角色的元素精通提高 125 点，持续 10 秒 | [a4_effects](../../src/gi_simulator/skills/albedo/mechanics.py) |
| `character:albedo.c1`<br>伊甸之花 | on_party_damage | 一命，刹那之花绽放时 | 为阿贝多自身恢复 1.2 点元素能量 | [on_party_damage](../../src/gi_simulator/skills/albedo/mechanics.py) |
| `character:albedo.c2`<br>显生之宙 | on_party_damage / action / before_hit | 二命，刹那之花绽放叠加 1 层生灭计数（至多 4 层，共用 30 秒）；施放诞生式·大地之潮时清除所有层数 | 每层使爆发伤害与生灭之花伤害提高等同于阿贝多防御力 30% 的附加基础伤害（按帧战斗中爆发初始与生灭之花分别在施放第 0 帧与第 75 帧读取防御力） | [before_hit](../../src/gi_simulator/skills/albedo/mechanics.py) |
| `character:albedo.c4`<br>神性之陨 | buffs / battle adapter | 四命，阳华领域中的当前场上角色（按帧战斗每 18 帧施加 1 秒效果） | 下落攻击伤害提高 30% | [collect_buffs](../../src/gi_simulator/skills/albedo/mechanics.py) |
| `character:albedo.c6`<br>无垢之土 | buffs / battle adapter | 六命，阳华领域中的当前场上角色受结晶护盾庇护或存在月笼时（按帧战斗每 18 帧施加 1 秒效果） | 造成的伤害提高 17% | [collect_buffs](../../src/gi_simulator/skills/albedo/mechanics.py) |

# character:lohen 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:lohen.skill`<br>奇兵诡出 | action / resolve_action / battle adapter | 施放元素战技「奇兵诡出」 | 切换至持续 13 秒的「奇谋」状态：普攻、重击与下落攻击转为冰元素伤害并改用战技倍率，普攻/重击命中积攒「欢悦」并产球 | [build_effects](../../src/gi_simulator/skills/lohen/mechanics.py) |
| `character:lohen.skill_etched`<br>镂骨彻心 | action / before_hit / after_hit | 奇谋状态中「欢悦」达到 100 点且本次奇谋施放次数未达上限（基础 3 次） | 消耗全部欢悦与争胜造成 4 段冰元素战技伤害；每点「争胜」提升原本伤害 0.40% | [build_effects](../../src/gi_simulator/skills/lohen/mechanics.py) |
| `character:lohen.will_to_win`<br>争胜 | on_party_damage | 奇谋状态中，队伍中附近其他角色造成伤害（每名角色每 0.1 秒至多一次） | 单次伤害不低于洛恩基础攻击力 1000% 时获得 20 点争胜，否则获得 1 点，基础上限 100 点 | [on_party_damage](../../src/gi_simulator/skills/lohen/mechanics.py) |
| `character:lohen.burst`<br>裁罚遂成 | action / before_hit | 施放元素爆发「裁罚遂成」 | 消耗所有争胜造成 6 段冰元素爆发伤害，每点争胜提升原本伤害 0.40%；奇谋状态中施放时延长奇谋 1.65 秒 | [build_effects](../../src/gi_simulator/skills/lohen/mechanics.py) |
| `character:lohen.a1`<br>禁问的训诫 | on_party_damage | 突破一，奇谋状态中其他角色单次伤害不低于洛恩基础攻击力的 3000% | 为洛恩额外积攒 60 点争胜 | [on_party_damage](../../src/gi_simulator/skills/lohen/mechanics.py) |
| `character:lohen.a4`<br>戏言的杰作 | on_event / buffs | 突破四，奇谋状态中其他角色对敌人触发冰元素相关反应 | 接下来 8 秒内该角色与洛恩的攻击力各提升 15% | [on_event](../../src/gi_simulator/skills/lohen/mechanics.py) |
| `character:lohen.a3`<br>兴尽且去来 | action / skill_level_bonuses | 固有天赋「兴尽且去来」，施放元素战技后（每 18 秒至多一次） | 获得「乘兴」效果使战技等级提高 1 级，持续 9 秒；若队伍其他角色任一技能等级不低于洛恩战技等级，持续时间额外延长 6 秒 | [skill_level_bonuses](../../src/gi_simulator/skills/lohen/mechanics.py) |
| `character:lohen.c1`<br>往昔微风，载满悲歌 | on_party_damage | 一命 | 争胜上限提升至 300 点（300%），奇谋中其他角色造成伤害积攒的争胜提升至 500% | [on_party_damage](../../src/gi_simulator/skills/lohen/mechanics.py) |
| `character:lohen.c2`<br>凡飞翔者，皆为靶标 | after_hit / action / buffs | 二命，奇谋状态中镂骨彻心命中或施放元素爆发后 4 秒内（每 4 秒至多一次） | 获得「破邪之刃」：下次奇谋普攻或重击命中额外造成 500% 攻击力冰元素范围伤害，并使附近其他角色元素精通提升 200 点，持续 8 秒 | [after_hit](../../src/gi_simulator/skills/lohen/mechanics.py) |
| `character:lohen.c4`<br>爱若流光，逝如欢歌 | action | 四命 | 奇谋中施放元素爆发时直接将争胜积攒至上限；切入奇谋时能量未满则回 15 点能量，已满则 15 秒内施放元素爆发后回 15 点能量 | [build_effects](../../src/gi_simulator/skills/lohen/mechanics.py) |
| `character:lohen.c6`<br>身沦魂销，唯余欢悦 | action / before_hit / after_hit / buffs | 六命 | 镂骨彻心命中或奇谋中施放元素爆发不消耗争胜且使欢悦回满；镂骨彻心与奇谋爆发暴伤 +175%；镂骨彻心最大次数 +2；下次镂骨彻心命中延长奇谋 1.25 秒（每 7 秒一次） | [before_hit](../../src/gi_simulator/skills/lohen/mechanics.py) |
| `character:lohen.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受乘兴/队伍天赋加成 | 战技在 3 命提升 3 级；爆发在 5 命提升 3 级；总等级封顶 15 | [talent_level](../../src/gi_simulator/skills/lohen/definition.py) |

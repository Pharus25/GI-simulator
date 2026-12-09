# character:valeriy 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:valeriy.momentum`<br>冲击势能与特殊重击 | action / battle resolve | 战技获得 40 点冲击势能；重击时（或施放战技/爆发后 0.8 秒内的普攻）冲击势能不少于 40 点 | 消耗全部冲击势能改为施放「臼炮直射·抵近轰击」（雷元素重击伤害），并获得 15 层持续 18 秒的「攻斥指令」 | [build_effects](../../src/gi_simulator/skills/valeriy/mechanics.py) |
| `character:valeriy.directive`<br>攻斥指令 | before_hit | 当前场上角色的普攻、重击、下落、战技或爆发命中（非辉映时为普通雷伤，辉映·星超导时为直接星超导雷伤） | 消耗 1 层攻斥指令，按瓦列里实时攻击力提高本次伤害的基础伤害 | [apply_directive_hit](../../src/gi_simulator/skills/valeriy/mechanics.py) |
| `character:valeriy.shield`<br>蓄雷护盾 | action | 施放元素战技 | 展开基于瓦列里攻击力的雷元素护盾（对雷伤 250% 吸收），持续 18 秒 | [cast_skill](../../src/gi_simulator/skills/valeriy/mechanics.py) |
| `character:valeriy.burst`<br>火力焦点·雷霰急袭 | action | 施放元素爆发 | 造成雷元素范围伤害并持续 12 秒降下雷霰重弹（快照面板） | [cast_burst](../../src/gi_simulator/skills/valeriy/mechanics.py) |
| `character:valeriy.a1`<br>与徐进弹幕为伴 | battle observe_hit | 突破一，雷霰重弹下坠期间，当前场上其他角色的雷元素攻击命中敌人 | 瓦列里获得 5 点冲击势能，每次爆发至多 80 点（四命 104 点） | [trigger_a1](../../src/gi_simulator/skills/valeriy/mechanics.py) |
| `character:valeriy.a4`<br>向防线缺口突击 | before_hit / prepare_reaction_damage | 突破四，攻斥指令生效时 | 依据特殊重击消耗的冲击势能进一步提升攻斥指令加成：辉映·星超导时每点 +0.9% 攻击力，否则 +0.3% | [directive_attack_ratio](../../src/gi_simulator/skills/valeriy/mechanics.py) |
| `character:valeriy.radiance`<br>极寒应变惯性 | battle adapter | 处于极星辉域中 | 瓦列里进入辉映·星超导状态 | [sync_radiance](../../src/gi_simulator/skills/valeriy/battle.py) |
| `character:valeriy.c1`<br>持续压制的时序 | action | 一命，首次施放战技；或进行特殊重击（每 15 秒一次） | 首次战技额外获得 150% 冲击势能（×2.5）；特殊重击恢复 6 点能量，超过 40 点部分每 10 点额外恢复 1.5 点，至多 15 点 | [cast_special_charged](../../src/gi_simulator/skills/valeriy/mechanics.py) |
| `character:valeriy.c2`<br>伴随冲阵的队型 | action / momentum overflow | 二命，施放战技后 18 秒；或护盾庇护下冲击势能溢出 | 全队元素精通 +100；溢出的冲击势能转为护盾吸收量（每点 +8% 攻击力，至多转化 20 点） | [gain_momentum](../../src/gi_simulator/skills/valeriy/mechanics.py) |
| `character:valeriy.c4`<br>不惧折损的韧性 | momentum | 四命 | 冲击势能上限 +30（至 130）、获取效率 +30%；突破一每次爆发获取上限提升至 104 点 | [momentum_cap](../../src/gi_simulator/skills/valeriy/mechanics.py) |
| `character:valeriy.c6`<br>穿透敌阵的威能 | before_hit / after_hit / prepare_reaction_damage | 六命，特殊重击与雷霰重弹自身及其命中后的 7 秒内 | 特殊重击与雷霰重弹伤害 +100%；命中后 7 秒内敌人受到雷元素伤害暴击率 +10%，星超导反应伤害暴击伤害 +40% | [apply_c6_hit](../../src/gi_simulator/skills/valeriy/mechanics.py) |
| `character:valeriy.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座或队伍天赋加成 | 普攻在 3 命提升 3 级；战技在 5 命提升 3 级；总等级封顶 15 | [talent_level](../../src/gi_simulator/skills/valeriy/definition.py) |

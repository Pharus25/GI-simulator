# character:diluc 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:diluc.skill`<br>逆焰之刃 | action | 施放元素战技（4 秒内可连续施放 3 段） | 按当前段数造成一次火元素伤害；首段施放进入冷却 | [build_effects](../../src/gi_simulator/skills/diluc/mechanics.py) |
| `character:diluc.burst`<br>黎明 | action | 施放元素爆发（按帧战斗用 burst[dot=N,explosion=0\|1] 指定火之鸟的命中） | 斩击、持续伤害（默认 4 次）与爆裂伤害（默认不命中，同 gcsim 的敌人位置）；获得火元素附魔（第 100 帧锁定面板） | [build_effects](../../src/gi_simulator/skills/diluc/mechanics.py) |
| `character:diluc.infusion`<br>火元素附魔 | before_hit | 黎明的火元素附魔持续期间（按命中时判断） | 迪卢克的普通攻击、重击与下落攻击转为火元素伤害（不能被其他附魔覆盖） | [before_own_hit](../../src/gi_simulator/skills/diluc/mechanics.py) |
| `character:diluc.a4`<br>熔毁之翼 | buffs | 突破四，黎明的火元素附魔持续期间 | 附魔持续时间延长 4 秒；火元素伤害加成 +20% | [collect_buffs](../../src/gi_simulator/skills/diluc/mechanics.py) |
| `character:diluc.c1`<br>罪罚裁断 | before_hit | 一命，敌人生命值高于 50%（无敌人生命值模型，由 DilucState.c1_enemy_above_half 显式开启） | 迪卢克造成的伤害 +15% | [before_own_hit](../../src/gi_simulator/skills/diluc/mechanics.py) |
| `character:diluc.c2`<br>炙热余烬 | finalize_action | 二命，迪卢克在场上受到伤害（动作带 incoming_damage；每 1.5 秒至多一次） | 每层攻击力 +10%、攻击速度 +5%，10 秒，至多 3 层 | [on_incoming_damage](../../src/gi_simulator/skills/diluc/mechanics.py) |
| `character:diluc.c4`<br>流火焦灼 | before_hit | 四命，逆焰之刃命中 2 秒后起 2 秒内（按帧战斗自动开启；显式接口由 activate_c4 确认） | 逆焰之刃伤害 +40% | [before_own_hit](../../src/gi_simulator/skills/diluc/mechanics.py) |
| `character:diluc.c6`<br>清算黑暗的炎之剑 | before_hit | 六命，施放逆焰之刃后 6 秒内的 2 次普通攻击 | 伤害 +30%，攻击速度 +30%（按帧战斗同 gcsim：只在上一动作也是普通攻击时生效）；逆焰之刃不重置普攻段数 | [before_own_hit](../../src/gi_simulator/skills/diluc/mechanics.py) |
| `character:diluc.expire`<br>迪卢克状态到期 | expiry | 逆焰之刃连续施放窗口、火元素附魔、二命、二命间隔、四命或六命到期 | 清除对应状态 | [expire_diluc](../../src/gi_simulator/skills/diluc/mechanics.py) |
| `character:diluc.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/diluc/definition.py) |

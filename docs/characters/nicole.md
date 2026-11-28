# character:nicole 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:nicole.skill`<br>圣言默示·未现之光 | action | 施放圣言默示·未现之光 | 造成火元素伤害；清除旧的虚己之赐与圣祝之引后，按施放时尼可的攻击力为全队赋予虚己之赐（攻击力提升，有上限，持续二十秒），并为尼可展开炽光护盾（火元素护盾，保护当前场上角色） | [cast_skill](../../src/gi_simulator/skills/nicole/mechanics.py) |
| `character:nicole.kenosis`<br>虚己之赐 | buffs | 虚己之赐持续期间 | 队伍中所有角色的攻击力提升施放时算出的固定数值；二命另提升三百点（不计入上限） | [collect_buffs](../../src/gi_simulator/skills/nicole/mechanics.py) |
| `character:nicole.a1`<br>分有 | battle | 突破一，虚己之赐持续期间切换到尼可以外的角色：持续在场三秒（魔导角色立即） | 该角色的虚己之赐升变为圣祝之引，额外提升三百点攻击力，直到虚己之赐结束；尼可以外的角色退场时还原（六命不还原）。显式接口中由调用方在状态中声明圣祝之引持有者 | [party_switch](../../src/gi_simulator/skills/nicole/battle.py) |
| `character:nicole.a4`<br>慕善 | before_hit / on_reaction_damage | 突破四，虚己之赐持续期间当前场上角色的元素伤害（含其触发的剧变反应伤害）命中敌人 | 尼可自己的虚己之赐升变为圣祝之引，持续八秒（六命持续到虚己之赐结束）；攻击力加成从下一次命中起生效（gcsim 在命中前已锁定本次面板） | [before_hit](../../src/gi_simulator/skills/nicole/mechanics.py) |
| `character:nicole.theosis`<br>圣祝之引 | buffs | 角色持有圣祝之引 | 攻击力额外提升三百点 | [collect_buffs](../../src/gi_simulator/skills/nicole/mechanics.py) |
| `character:nicole.burst`<br>圣言默示·天路历程 | action | 施放圣言默示·天路历程 | 造成火元素伤害，命中后进入默观颂祷模式，持续二十秒，重新施放时重置 | [after_hit](../../src/gi_simulator/skills/nicole/mechanics.py) |
| `character:nicole.projection`<br>奥迹造影 | before_hit / on_reaction_damage | 默观颂祷模式中，当前场上角色的攻击或其触发的剧变反应伤害命中敌人；每三秒至多一次，每次进入模式后至多四次 | 三十帧后召唤奥迹造影协同攻击：按该角色的元素与攻击力造成伤害，视为由该角色造成，不附着元素 | [trigger_projection](../../src/gi_simulator/skills/nicole/mechanics.py) |
| `character:nicole.rite`<br>魔导·秘仪 | before_hit | 队伍中至少两名魔女会角色，奥迹造影（含合一）由魔女会角色造成 | 额外造成相当于尼可攻击力百分之三百的伤害（gcsim；本地数据未收录） | [apply_rite](../../src/gi_simulator/skills/nicole/mechanics.py) |
| `character:nicole.c1`<br>「不要惧怕，蒙眷爱的人之子呀」 | before_hit / on_reaction_damage | 一命，当前场上角色的攻击或其触发的剧变反应伤害命中敌人；每六秒至多一次 | 三十帧后召唤奥迹造影·合一：该角色攻击力百分之六百的对应元素伤害，视为由该角色造成 | [trigger_c1](../../src/gi_simulator/skills/nicole/mechanics.py) |
| `character:nicole.c2`<br>「我要教导你，指引你应走的路」 | before_hit | 二命，角色的虚己之赐升变为圣祝之引 | 持有期间每零点三秒使敌人对应元素抗性降低百分之二十五一秒（gcsim），同元素不叠加；升变当次命中即生效（剧变反应伤害引起的升变从下一次命中起生效） | [upgrade](../../src/gi_simulator/skills/nicole/mechanics.py) |
| `character:nicole.c4`<br>「向左或向右，无论你行往何方」 | before_hit | 四命，角色的虚己之赐升变为圣祝之引（每名角色每十六秒至多一次） | 获得先导之佑二十秒：普攻、重击、下落攻击、战技与爆发伤害提升尼可攻击力的百分之七十，生效八次后解除 | [apply_c4](../../src/gi_simulator/skills/nicole/mechanics.py) |
| `character:nicole.c6`<br>「这便是正确的道路，莫要彷徨」 | before_hit | 六命，尼可的虚己之赐升变为圣祝之引；或拥有圣祝之引的角色造成伤害 | 队伍中所有拥有虚己之赐的角色一同升变，圣祝之引不再还原；拥有圣祝之引的角色伤害无视敌人百分之四十防御 | [before_hit](../../src/gi_simulator/skills/nicole/mechanics.py) |
| `character:nicole.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/nicole/definition.py) |

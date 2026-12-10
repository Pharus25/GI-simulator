# character:prune 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:prune.skill`<br>叮铃铃·猎魔之音 | action / battle adapter | 施放元素战技 | 造成风元素伤害，命中产生 5 个风元素微粒；该次攻击触发扩散或星扩散时，6 秒内可重新施放咚锵锵·裁魔之惩（记下被扩散的元素，星扩散为冰元素；显式接口由 PruneInputs.element 声明） | [build_effects](../../src/gi_simulator/skills/prune/mechanics.py) |
| `character:prune.recast`<br>咚锵锵·裁魔之惩 | action | 重新施放窗口内再次施放元素战技 | 造成先前被扩散元素的元素战技伤害；视为元素转化后的狩灾誓锤（触发振铃同心、一命、二命与四命） | [build_effects](../../src/gi_simulator/skills/prune/mechanics.py) |
| `character:prune.burst`<br>铃鸣·狩魔之刻 | action / battle adapter | 施放元素爆发 | 造成风元素伤害，随后诱巫饵铃进入寻猎模式（12 秒）：每隔一段时间造成风元素范围伤害（元素爆发伤害） | [battle_adapter](../../src/gi_simulator/skills/prune/battle.py) |
| `character:prune.a1`<br>裁断追惩 | battle adapter | 突破一；寻猎模式的诱巫饵铃伤害触发扩散或星扩散（1.2 秒一次） | 狩灾誓锤砸下，造成布伦妮攻击力 150% 的对应元素伤害（元素爆发伤害，不附着元素） | [battle_adapter](../../src/gi_simulator/skills/prune/battle.py) |
| `character:prune.a4`<br>振铃同心 | after_hit / buffs | 突破四；元素转化后的狩灾誓锤命中敌人 | 其他角色获得振铃鼓舞 5 秒：普攻、重击、下落攻击、战技与爆发伤害提升，按命中时布伦妮攻击力超过 2000 的部分每点 0.025%，至多 50%（gcsim 的攻击修正，锁面板的攻击命中时仍实时生效） | [after_hit](../../src/gi_simulator/skills/prune/mechanics.py) |
| `character:prune.rite`<br>魔导·秘仪 | on_event | 队伍至少两名魔女会成员（gcsim）；处于振铃鼓舞的魔女会角色触发元素反应 | 布伦妮攻击力 +60%，5 秒；触发的是扩散时，该角色攻击力 +30%，5 秒 | [on_event](../../src/gi_simulator/skills/prune/mechanics.py) |
| `character:prune.c1`<br>立下寻救的誓言，旅途由此开端 | battle adapter | 一命；元素转化后的狩灾誓锤命中敌人 | 为布伦妮恢复 2 点元素能量，1.8 秒一次 | [battle_adapter](../../src/gi_simulator/skills/prune/battle.py) |
| `character:prune.c2`<br>整理杂乱的包袱，元素妙力果然 | after_hit / buffs | 二命；寻猎模式期间 | 布伦妮攻击力 +10%；诱巫饵铃与元素转化后的狩灾誓锤命中时再 +5%，至多 40%；重新施放爆发时重置 | [collect_buffs](../../src/gi_simulator/skills/prune/mechanics.py) |
| `character:prune.c4`<br>循风同行回头看，影子还缺一半 | battle adapter | 四命；咚锵锵·裁魔之惩或突破一的狩灾誓锤命中敌人（0.1 秒一次） | 誓锤弹起落下，造成攻击力 80% 的对应元素伤害（伤害类型同原攻击，不附着元素，沿用命中时的攻击属性） | [battle_adapter](../../src/gi_simulator/skills/prune/battle.py) |
| `character:prune.c6`<br>故事结尾在这儿，念给伙伴听完 | action / on_event / battle adapter | 六命 | 寻猎持续时间延长 4 秒；处于振铃鼓舞的角色触发元素反应后，布伦妮攻击力 +350 点 5.5 秒，当前场上处于振铃鼓舞的其他角色攻击力 +350 点（gcsim 每 0.5 秒检查一次） | [on_event](../../src/gi_simulator/skills/prune/mechanics.py) |
| `character:prune.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/prune/definition.py) |

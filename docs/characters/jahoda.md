# character:jahoda 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:jahoda.lunar_moonsign`<br>月兆祝赐·檐上趱行 | reaction_capabilities | 雅珂达在队伍中 | 雅珂达计为月兆角色，队伍月兆提升一级；不开启月反应 | [reaction_capabilities](../../src/gi_simulator/skills/jahoda/mechanics.py) |
| `character:jahoda.skill`<br>奇策·财富分配方案 | action / battle adapter | 施放元素战技（单目标视为总能触及敌人；烟雾弹不模拟） | 进入掠影追袭，按敌人身上的火、水、雷、冰元素装填呼噜噜秘藏瓶；持续时间结束或再次施放时清空，造成风元素伤害，装满时造成更高的伤害并退出掠影追袭；清空时进入冷却，命中产生四个风元素微粒 | [battle_adapter](../../src/gi_simulator/skills/jahoda/battle.py) |
| `character:jahoda.meowball`<br>软绒绒猫猫球 | battle adapter | 月兆·满辉，呼噜噜秘藏瓶装满 | 此后间歇性发射软绒绒猫猫球（共十枚），造成秘藏瓶吸收元素的伤害；命中时为雅珂达恢复两点元素能量，三点五秒一次 | [battle_adapter](../../src/gi_simulator/skills/jahoda/battle.py) |
| `character:jahoda.burst`<br>秘器·猎人的七道具 | action / battle adapter | 施放元素爆发 | 造成风元素伤害并取出两枚猫型家用互助协调器：持续治疗当前场上角色（基于攻击力）；月兆·满辉时吸收敌人身上的火、水、雷、冰元素，持续造成对应元素的伤害（基于攻击力） | [build_effects](../../src/gi_simulator/skills/jahoda/mechanics.py) |
| `character:jahoda.a1`<br>索酬的巧计 | action / battle adapter | 突破一；队伍中火、水、雷、冰元素角色数量最多的元素（数量相同时按此顺序） | 火元素：协调器伤害为原本的 130%；水元素：治疗量为原本的 120%；雷元素：协调器增加一个；冰元素：攻击间隔减少 10% | [a1_elements](../../src/gi_simulator/skills/jahoda/mechanics.py) |
| `character:jahoda.a4`<br>蜜莓的嘉赏 | action | 突破四；协调器治疗当前场上角色时，该角色生命值高于 70% | 该角色元素精通提升 100 点，持续 6 秒；同时对生命值最低的角色进行额外治疗（gcsim 同样以高于 70% 为条件） | [robot_heal](../../src/gi_simulator/skills/jahoda/mechanics.py) |
| `character:jahoda.c1`<br>再来一瓶！ | battle adapter | 一命；软绒绒猫猫球命中敌人，50% 概率 | 弹跳一次，对附近的敌人造成对应元素伤害（单目标弹回同一敌人） | [battle_adapter](../../src/gi_simulator/skills/jahoda/battle.py) |
| `character:jahoda.c2`<br>律贼的临机应变 | action | 二命，月兆·满辉，突破一 | 索酬的巧计还记录剩余元素中角色数量最多的元素，至多两种效果生效 | [a1_elements](../../src/gi_simulator/skills/jahoda/mechanics.py) |
| `character:jahoda.c4`<br>尘沙之上的野莓 | battle adapter | 四命；协调器发生元素转化 | 为雅珂达回复四点元素能量（每个协调器一次） | [battle_adapter](../../src/gi_simulator/skills/jahoda/battle.py) |
| `character:jahoda.c6`<br>最渺小的幸运 | action | 六命，月兆·满辉，呼噜噜秘藏瓶装满 | 二十秒内队伍中的月兆角色暴击率提升 5%，暴击伤害提升 40% | [fill_flask_damage](../../src/gi_simulator/skills/jahoda/mechanics.py) |
| `character:jahoda.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/jahoda/definition.py) |

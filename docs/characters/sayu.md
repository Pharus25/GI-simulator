# character:sayu 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:sayu.skill`<br>呜呼流·风隐急进 | action | 施放元素战技（支持点按 skill、极短按 skill[short_hold=1] 与长按 skill[hold=N]，N 至多 600 帧） | 点按造成 1 次风风轮伤害与风风轮舞踢点按伤害；长按每 0.5 秒造成风风轮伤害，结束时造成风风轮舞踢长按伤害；施放时锁面板 | [build_effects](../../src/gi_simulator/skills/sayu/mechanics.py) |
| `character:sayu.skill_absorb`<br>呜呼流·风隐急进·元素转化 | battle adapter / action | 长按或极短按风风轮状态下接触水、火、冰、雷元素（单目标按敌人或自身附着判定，每次施放至多一次） | 风风轮与风风轮舞踢命中后 1 帧额外造成对应元素伤害 | [battle_adapter](../../src/gi_simulator/skills/sayu/battle.py) |
| `character:sayu.burst`<br>呜呼流·影貉缭乱 | action | 施放元素爆发 | 造成风元素范围伤害并为全队恢复生命值，召唤持续 12 秒的不倒貉貉（第 145 帧起每 90 帧行动一次，共 6 次；施放时锁面板） | [build_effects](../../src/gi_simulator/skills/sayu/mechanics.py) |
| `character:sayu.daruma`<br>不倒貉貉 | periodic | 不倒貉貉每次周期行动（按当前场上角色生命值比例判定，一命无视限制） | 当前场上角色生命值 > 70% 时攻击敌人；<= 70% 时治疗当前场上角色 | [daruma_tick](../../src/gi_simulator/skills/sayu/mechanics.py) |
| `character:sayu.a1`<br>更加合适的人选 | on_event | 突破一，早柚在场上触发扩散或星扩散反应（每 2 秒至多一次） | 为全队恢复 300 + 120% 元素精通的生命值 | [on_event](../../src/gi_simulator/skills/sayu/mechanics.py) |
| `character:sayu.a4`<br>早柚不用工作啦 | passive | 突破四（联机额外治疗与范围扩大，单目标单人战斗无额外数值） | 不倒貉貉攻击范围扩大，治疗时为身边其他场上角色恢复 20% 生命值 | [build_effects](../../src/gi_simulator/skills/sayu/mechanics.py) |
| `character:sayu.c1`<br>一心二用之术 | periodic | 一命，不倒貉貉行动时 | 无视生命值限制，同时攻击敌人并治疗当前场上角色 | [daruma_actions](../../src/gi_simulator/skills/sayu/mechanics.py) |
| `character:sayu.c2`<br>理清逃跑路线 | before_hit | 二命，点按风风轮舞踢或长按风风轮状态中每 0.5 秒（至多 20 层） | 本次风风轮舞踢（含元素转化踢击）造成的伤害提高 3.3% × 层数，至多 66% | [before_own_hit](../../src/gi_simulator/skills/sayu/mechanics.py) |
| `character:sayu.c4`<br>偷懒的新方法 | on_event | 四命，早柚在场上触发扩散或星扩散反应（每 2 秒至多一次） | 恢复 1.2 点元素能量 | [on_event](../../src/gi_simulator/skills/sayu/mechanics.py) |
| `character:sayu.c6`<br>呼呼大睡时间 | before_hit / periodic | 六命，不倒貉貉攻击与治疗时（读取爆发施放时锁定的元素精通与攻击力） | 每点元素精通使不倒貉貉攻击额外造成 0.2% 攻击力伤害（至多 400%）、治疗量提高 3 点（至多 6000） | [before_own_hit](../../src/gi_simulator/skills/sayu/mechanics.py) |
| `character:sayu.expire`<br>早柚状态到期 | expiry | 突破一/四命内置冷却或不倒貉貉持续时间结束 | 重置冷却标记或结束不倒貉貉状态 | [expire_sayu](../../src/gi_simulator/skills/sayu/mechanics.py) |
| `character:sayu.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技/普通攻击受队伍天赋加成 | 爆发在 3 命提升三级；战技在 5 命提升三级；总等级封顶 15，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/sayu/definition.py) |

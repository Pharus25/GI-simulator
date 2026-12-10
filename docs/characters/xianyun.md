# character:xianyun 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:xianyun.skill`<br>朝起鹤云 | action / battle adapter | 施放元素战技进入鹤云幻化状态，至多连续施放 3 次步天梯（第 1/2/3 次持续 220/238/179 帧） | 步天梯对同一敌人仅造成 1 次战技风元素伤害（无附着）；状态下坠地冲击转为对应段数的闲云冲击波（视为下落攻击伤害，1U 风元素，独立附着），命中产生 5 个风元素微粒（六命免冷却施放除外）；未释放闲云冲击波而结束状态时战技冷却减少 3 秒 | [build_effects](../../src/gi_simulator/skills/xianyun/mechanics.py) |
| `character:xianyun.burst`<br>暮集竹星 | action / before_hit / battle adapter | 施放元素爆发（第 75 帧生效），召唤持续 16 秒的竹星与 8 层仙力助推 | 造成 1U 风元素爆发伤害并为全队恢复生命值，之后每 2.5 秒持续治疗全队（共 7 次）；当前场上角色造成下落攻击坠地冲击伤害时消耗 1 层仙力助推，5 帧后造成 1U 风元素竹星协同伤害（标准爆发 ICD） | [apply_adeptal_assistance](../../src/gi_simulator/skills/xianyun/mechanics.py) |
| `character:xianyun.a1`<br>霜翎高逐祥风势 | after_hit / buffs | 解锁突破一后，闲云冲击波命中敌人 | 每命中一名敌人使全队获得 1 层「风翎」，持续 20 秒（各层独立计时），至多 4 层，下落攻击暴击率提升 4%/6%/8%/10% | [collect_buffs](../../src/gi_simulator/skills/xianyun/mechanics.py) |
| `character:xianyun.a4`<br>细想应是洞中仙 | before_hit | 解锁突破四且竹星拥有仙力助推时，当前场上角色的下落攻击坠地冲击命中 | 按闲云攻击力的 200%（二命 400%）提高该次坠地冲击基础伤害，上限 9000（二命 18000）；单次攻击仅对一名敌人生效，每个角色每 0.4 秒至多触发一次 | [apply_adeptal_assistance](../../src/gi_simulator/skills/xianyun/mechanics.py) |
| `character:xianyun.c1`<br>借风洗尘缘 | battle adapter | 解锁一命 | 朝起鹤云可用次数增加 1 次（共 2 次充能） | [battle_adapter](../../src/gi_simulator/skills/xianyun/battle.py) |
| `character:xianyun.c2`<br>鹤唳远人间 | action / buffs / before_hit | 解锁二命后施放步天梯 | 闲云攻击力提升 20%，持续 15 秒；并将突破四的坠地冲击附加基础伤害倍率提升至 400%、上限提升至 18000 | [collect_buffs](../../src/gi_simulator/skills/xianyun/mechanics.py) |
| `character:xianyun.c4`<br>奥妙烹黍珠 | after_hit | 解锁四命后，鹤云幻化期间的闲云冲击波命中敌人（每 5 秒至多一次） | 根据施展的 1/2/3 次步天梯，为全队恢复闲云攻击力 50%/80%/150% 的生命值 | [after_hit](../../src/gi_simulator/skills/xianyun/mechanics.py) |
| `character:xianyun.c6`<br>知是留云僊 | before_hit / action / battle adapter | 解锁六命 | 闲云冲击波暴击伤害按步天梯段数（1/2/3）提升 15%/35%/70%；施放元素爆发后 16 秒内至多 8 次施放朝起鹤云不进入冷却（此类施放的闲云冲击波不产球） | [apply_c6_crit_damage](../../src/gi_simulator/skills/xianyun/mechanics.py) |

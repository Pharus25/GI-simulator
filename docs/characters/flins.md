# character:flins 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:flins.lunar_enable`<br>月兆祝赐·旧世潜藏 | reaction_capabilities | 菲林斯在队伍中 | 队伍的感电转为月感电；菲林斯计为月兆角色，队伍月兆提升一级 | [reaction_capabilities](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.lunar_base`<br>月感电基础伤害提升 | prepare_reaction_damage | 队伍角色造成月感电伤害（含直接月感电） | 基于菲林斯攻击力，每 100 点提升 0.7% 基础伤害，至多 14% | [prepare_reaction_damage](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.flame`<br>幽焰显迹 | action / resolve_action | 施放元素战技 | 十秒内普攻与重击转为按战技等级计算的雷元素伤害，战技替换为北国枪阵；离场时结束 | [enter_flame](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.spearstorm`<br>北国枪阵 | action | 幽焰显迹期间施放元素战技（独立冷却六秒，一命四秒，不受其他效果影响） | 造成雷元素战技伤害，六秒内元素爆发替换为雷霆交响 | [build_effects](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.burst`<br>旧仪·夜客致访 | action | 施放元素爆发 | 一次雷元素爆发伤害，随后两次中间段与一次最终段直接月感电伤害；满辉且存在雷暴云时再加两次中间段 | [build_effects](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.symphony`<br>雷霆交响 | action | 北国枪阵后六秒内施放元素爆发（消耗 30 点能量，不受元素爆发冷却限制） | 一次直接月感电伤害；满辉且存在雷暴云时再加一次 | [build_effects](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.a1`<br>寒冬的交响 | prepare_reaction_damage | 突破一，队伍月兆为满辉 | 菲林斯参与的月感电伤害提升 20% | [prepare_reaction_damage](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.a4`<br>幽焰的呢喃 | buffs | 突破四 | 元素精通提升攻击力的 8%，至多 160 点（四命 10%、220 点） | [collect_buffs](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.c1`<br>拨开雪翳之幕 | on_event | 一命，队伍触发月感电反应，5.5 秒一次 | 菲林斯恢复 8 点元素能量；北国枪阵冷却缩短为四秒 | [on_event](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.c2`<br>渡越魍魉之墙 | after_hit | 二命，北国枪阵后六秒内下一次普攻命中 | 额外造成攻击力 50% 的直接月感电伤害 | [after_own_hit](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.c2_shred`<br>渡越魍魉之墙·满辉 | after_hit | 二命，满辉，菲林斯在场时其雷元素攻击命中 | 敌人雷元素抗性降低 25%，持续七秒 | [after_own_hit](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.c4`<br>荒山嘶啭之夜 | buffs | 四命 | 菲林斯攻击力提升 20%，并强化幽焰的呢喃 | [collect_buffs](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.c6`<br>歌与亡者之舞 | prepare_reaction_damage | 六命 | 菲林斯的月感电伤害擢升 35%；满辉时全队月感电伤害再擢升 10% | [prepare_reaction_damage](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.expire`<br>菲林斯状态到期 | expiry | 幽焰显迹、雷霆交响窗口、二命窗口或一命限频结束；或菲林斯离场 | 清除对应状态 | [expire_flins](../../src/gi_simulator/skills/flins/mechanics.py) |
| `character:flins.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/flins/definition.py) |

# character:baizhu 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:baizhu.sprite`<br>游丝徵灵 | action | 施放元素战技 | 三次草元素战技伤害，返回后为全队恢复生命值 | [build_effects](../../src/gi_simulator/skills/baizhu/mechanics.py) |
| `character:baizhu.shield`<br>无郤气护盾 | action / periodic | 施放元素爆发 | 护盾每 2.5 秒刷新；刷新或结束时治疗当前场上角色并释放灵气脉（只记录护盾吸收量） | [shield_refresh](../../src/gi_simulator/skills/baizhu/mechanics.py) |
| `character:baizhu.a1`<br>五运终天 | buffs | 突破一，按当前场上角色的生命值比例 | 低于 50%：治疗加成 +20%；不低于 50%：草元素伤害加成 +25% | [collect_buffs](../../src/gi_simulator/skills/baizhu/mechanics.py) |
| `character:baizhu.a4`<br>木运之岁 | action | 突破四，受到无郤气护盾治疗 | 6 秒内该角色的绽放类与燃烧伤害、激化加成、月绽放按白术生命值提升（至多按 50000 计） | [shield_refresh](../../src/gi_simulator/skills/baizhu/mechanics.py) |
| `character:baizhu.c2`<br>动静精明 | after_hit | 二命，当前场上角色的攻击命中，5 秒一次 | 攻击力 250% 的草元素战技伤害，并治疗当前场上角色 | [after_hit](../../src/gi_simulator/skills/baizhu/mechanics.py) |
| `character:baizhu.c4`<br>法古观冥 | action | 四命，施放元素爆发 | 全队元素精通提升 80 点，持续 15 秒 | [build_effects](../../src/gi_simulator/skills/baizhu/mechanics.py) |
| `character:baizhu.c6`<br>真邪合离 | before_hit | 六命，灵气脉 | 伤害提高白术生命值上限的 8%（游丝徵灵命中产生护盾未实现） | [apply_hit_modifiers](../../src/gi_simulator/skills/baizhu/mechanics.py) |
| `character:baizhu.expire`<br>白术状态到期 | expiry | 脉摄宣明结束或二命限频结束 | 清除对应状态 | [expire_baizhu](../../src/gi_simulator/skills/baizhu/mechanics.py) |
| `character:baizhu.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/baizhu/definition.py) |

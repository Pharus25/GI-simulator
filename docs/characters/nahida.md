# character:nahida 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:nahida.seed`<br>蕴种印 | after_hit | 元素战技命中 | 为敌人施加 25 秒蕴种印（本次命中自身触发的反应先于施加，不触发灭净三业） | [after_hit](../../src/gi_simulator/skills/nahida/mechanics.py) |
| `character:nahida.tri_karma`<br>灭净三业 | on_event / on_reaction_damage | 对蕴种印敌人触发元素反应，或其受到绽放 / 超绽放 / 烈绽放伤害，且间隔就绪 | 造成攻击力与元素精通计算的草元素战技伤害 | [trigger_karma](../../src/gi_simulator/skills/nahida/mechanics.py) |
| `character:nahida.shrine`<br>摩耶之殿 | action | 施放元素爆发（单目标：纳西妲与当前场上角色始终在领域内） | 按队伍火 / 雷 / 水角色数：灭净三业增伤、触发间隔缩短、领域时长延长 | [element_counts](../../src/gi_simulator/skills/nahida/mechanics.py) |
| `character:nahida.a1`<br>净善摄受明论 | buffs | 突破一，摩耶之殿持续期间 | 当前场上角色元素精通提升队伍最高精通的 25%（施放时计算，至多 250） | [collect_buffs](../../src/gi_simulator/skills/nahida/mechanics.py) |
| `character:nahida.a4`<br>慧明缘觉智论 | before_hit | 突破四，灭净三业 | 精通超过 200 的部分每点：伤害 +0.1%（至多 80%）、暴击率 +0.03%（至多 24%） | [apply_hit_modifiers](../../src/gi_simulator/skills/nahida/mechanics.py) |
| `character:nahida.c1`<br>心识蕴藏之种 | action | 一命 | 计算摩耶之殿元素角色数时，火、雷、水各额外计入 1 名 | [element_counts](../../src/gi_simulator/skills/nahida/mechanics.py) |
| `character:nahida.c2`<br>正等善见之根 | prepare_reaction_damage / on_event | 二命，敌人处于蕴种印 | 燃烧 / 绽放类可暴击（20% / 100%）；月绽放暴击率 +10%、暴伤 +20%；激化类反应后防御降低 30% | [prepare_reaction_damage](../../src/gi_simulator/skills/nahida/mechanics.py) |
| `character:nahida.c4`<br>比量现行之茎 | buffs | 四命，敌人处于蕴种印 | 纳西妲元素精通提升 100 点（单目标） | [collect_buffs](../../src/gi_simulator/skills/nahida/mechanics.py) |
| `character:nahida.c6`<br>大辨圆成之实 | after_hit | 六命，施放爆发后 10 秒内普攻或重击命中蕴种印敌人，0.2 秒一次、至多 6 次 | 攻击力 200% + 元素精通 400% 的草元素战技伤害 | [after_hit](../../src/gi_simulator/skills/nahida/mechanics.py) |
| `character:nahida.expire`<br>纳西妲状态到期 | expiry | 蕴种印、摩耶之殿、六命或限频结束 | 清除对应状态 | [expire_nahida](../../src/gi_simulator/skills/nahida/mechanics.py) |
| `character:nahida.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/nahida/definition.py) |

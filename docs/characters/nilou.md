# character:nilou 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:nilou.pirouette`<br>翩转 | action / resolve_action | 施放元素战技 | 十秒内普攻转为剑舞步、战技转为旋舞步；第三段舞步结束翩转（离场时结束） | [build_effects](../../src/gi_simulator/skills/nilou/mechanics.py) |
| `character:nilou.prayer`<br>祷月 | action | 以剑舞步完成第三段 | 八秒内普攻转为剑舞步，最后一击释放水月 | [finish_steps](../../src/gi_simulator/skills/nilou/mechanics.py) |
| `character:nilou.aura`<br>净天水环 | action / periodic | 以旋舞步完成第三段 | 持续为敌人附着水元素（每 0.5 秒，按 1.9 秒附着计时） | [finish_steps](../../src/gi_simulator/skills/nilou/mechanics.py) |
| `character:nilou.burst`<br>浮莲舞步·远梦聆泉 | action / after_hit | 施放元素爆发 | 按生命值上限的水元素伤害，命中后施加永世流沔，短暂间隔后再造成伤害 | [after_own_hit](../../src/gi_simulator/skills/nilou/mechanics.py) |
| `character:nilou.a1`<br>金杯的丰馈 | action / bloom_core_lifetime | 突破一，队伍只有草、水角色且两种都有；完成第三段舞步 | 全队获得 30 秒金杯的丰馈：绽放改为生成丰穰之核（快速迸发、不能超绽放 / 烈绽放）；草原核或丰穰之核爆炸命中角色后全队精通 +100（10 秒） | [bloom_core_lifetime](../../src/gi_simulator/skills/nilou/mechanics.py) |
| `character:nilou.a4`<br>翩舞永世之梦 | prepare_reaction_damage | 突破四，金杯的丰馈期间丰穰之核伤害 | 妮露生命值上限超过 30000 的部分每 1000 点提升 9%，至多 400% | [prepare_reaction_damage](../../src/gi_simulator/skills/nilou/mechanics.py) |
| `character:nilou.c1`<br>却月的轻舞 | buffs / action | 一命 | 水月伤害提升 65%；净天水环延长 6 秒 | [apply_hit_modifiers](../../src/gi_simulator/skills/nilou/mechanics.py) |
| `character:nilou.c2`<br>星天的花雨 | after_hit / on_reaction_damage | 二命，金杯的丰馈期间 | 水元素伤害后敌人水抗 -35%；绽放 / 月绽放伤害后草抗 -35%（10 秒） | [after_own_hit](../../src/gi_simulator/skills/nilou/mechanics.py) |
| `character:nilou.c4`<br>挽漪的节音 | after_hit | 四命，翩转状态的第三段舞步命中 | 恢复 15 点能量，元素爆发伤害提升 50%（8 秒） | [after_own_hit](../../src/gi_simulator/skills/nilou/mechanics.py) |
| `character:nilou.c6`<br>断霜的弦歌 | buffs | 六命 | 每 1000 点生命值上限暴击率 +0.6%、暴伤 +1.2%（至多 30% / 60%） | [collect_buffs](../../src/gi_simulator/skills/nilou/mechanics.py) |
| `character:nilou.expire`<br>妮露状态到期 | expiry | 翩转、祷月、净天水环、金杯的丰馈或命座效果结束，或离场 | 清除对应状态 | [expire_nilou](../../src/gi_simulator/skills/nilou/mechanics.py) |
| `character:nilou.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/nilou/definition.py) |

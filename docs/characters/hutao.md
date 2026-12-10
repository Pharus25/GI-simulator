# character:hutao 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:hutao.paramita`<br>彼岸蝶舞 | action / buffs | 施放蝶引来生 | 消耗 30% 当前生命值；按生命值上限提高攻击力（不超过基础攻击力 400%），普攻、重击、下落转为火元素 | [enter_paramita](../../src/gi_simulator/skills/hutao/mechanics.py) |
| `character:hutao.blossom`<br>血梅香 | after_hit / battle | 彼岸蝶舞期间重击命中（二命：安神秘法命中） | 每 4 秒造成一次火元素战技伤害 | [build_effects](../../src/gi_simulator/skills/hutao/mechanics.py) |
| `character:hutao.burst`<br>安神秘法 | action | 施放元素爆发 | 火元素伤害并治疗胡桃；施放时生命值不高于 50% 时伤害与治疗更高 | [build_effects](../../src/gi_simulator/skills/hutao/mechanics.py) |
| `character:hutao.a1`<br>蝶隐之时 | expiry / switch | 突破一，彼岸蝶舞结束（到期或退场） | 除胡桃外的队伍角色暴击率提高 12%，持续 8 秒 | [end_paramita](../../src/gi_simulator/skills/hutao/mechanics.py) |
| `character:hutao.a4`<br>血之灶火 | buffs | 突破四，胡桃生命值不高于 50% | 火元素伤害加成提高 33% | [collect_buffs](../../src/gi_simulator/skills/hutao/mechanics.py) |
| `character:hutao.c2`<br>最不安神晴又复雨 | before_hit | 二命 | 血梅香伤害提高胡桃生命值上限的 10%；安神秘法命中也施加血梅香 | [apply_hit_modifiers](../../src/gi_simulator/skills/hutao/mechanics.py) |
| `character:hutao.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/hutao/definition.py) |

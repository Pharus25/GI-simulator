# character:sigewinne 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:sigewinne.skill`<br>弹跳水疗法 | action | 施放元素战技（可点按或两段长按蓄力） | 发射激愈水球弹跳 5 次，按生命值上限造成水伤、治疗除自身外全队并在末次治疗自身；产生 2 枚源水之滴并触发流涌之刃 | [cast_skill](../../src/gi_simulator/skills/sigewinne/mechanics.py) |
| `character:sigewinne.bubble_tier`<br>蓄力激愈水球 | before_hit / prepare_healing | 长按蓄力施放战技（1/2 级） | 每级使激愈水球伤害与治疗量提升 5%，每次弹跳降低 1 级 | [apply_hit_modifiers](../../src/gi_simulator/skills/sigewinne/mechanics.py) |
| `character:sigewinne.bond_energy`<br>源水之滴与生命之契回能 | action / on_health_events | 吸收源水之滴获得生命值上限 10% 的生命之契，且生命之契被清除时 | 每清除 2000 点生命之契恢复 1 点元素能量，至多 5 点 | [on_health_events](../../src/gi_simulator/skills/sigewinne/mechanics.py) |
| `character:sigewinne.burst`<br>过饱和心意注射 | action | 施放元素爆发 | 吸收附近源水之滴，并基于生命值上限持续造成水元素范围伤害 | [cast_burst](../../src/gi_simulator/skills/sigewinne/mechanics.py) |
| `character:sigewinne.a1`<br>应有适当的休憩 | action / buffs / before_hit | 解锁突破一后施放战技，持续 18 秒（10 层静养计数） | 希格雯获得 8% 水元素伤害加成；后台队友元素战技命中时消耗 1 层，按希格雯超过 30000 的生命值上限每 1000 点提升 80 点伤害（上限 2800） | [apply_hit_modifiers](../../src/gi_simulator/skills/sigewinne/mechanics.py) |
| `character:sigewinne.a4`<br>细致入微的诊疗 | buffs | 解锁突破四 | 基于全队当前生命之契总和，每 1000 点提升希格雯 3% 治疗加成（上限 30%） | [collect_buffs](../../src/gi_simulator/skills/sigewinne/mechanics.py) |
| `character:sigewinne.c1`<br>「最快乐的精灵，可否懂得焦虑」 | action / before_hit | 解锁一命 | 激愈水球额外弹跳 3 次且前 3 次不降级；每次弹跳增加 1 层静养计数；静养计数改为每 1000 点生命值上限提升 100 点伤害（上限 3500） | [apply_hit_modifiers](../../src/gi_simulator/skills/sigewinne/mechanics.py) |
| `character:sigewinne.c2`<br>「最仁慈的精灵，可否化解仇敌」 | action / after_hit | 解锁二命 | 施放战技与爆发期间生成生命值上限 30% 的水球护盾；激愈水球或过饱和心意注射命中敌人后降低其 35% 水抗，持续 8 秒 | [after_hit](../../src/gi_simulator/skills/sigewinne/mechanics.py) |
| `character:sigewinne.c4`<br>「最美丽的精灵，可否拒绝衰朽」 | action | 解锁四命 | 过饱和心意注射的持续时间延长 3 秒 | [battle_adapter](../../src/gi_simulator/skills/sigewinne/battle.py) |
| `character:sigewinne.c6`<br>「最光辉的精灵，可否为我祷告」 | after_healing / before_hit | 解锁六命且希格雯进行治疗后 15 秒内 | 基于生命值上限每 1000 点提升过饱和心意注射 0.4% 暴击率（上限 20%）与 2.2% 暴击伤害（上限 110%） | [apply_hit_modifiers](../../src/gi_simulator/skills/sigewinne/mechanics.py) |

# character:dehya 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:dehya.skill`<br>熔铁流狱 · 净焰剑狱 | build_effects | 施放元素战技且场上无自己的净焰剑狱时 | 造成火元素范围伤害并产生持续 12 秒的净焰剑狱领域；领域存在时队友攻击命中敌人每 2.5 秒触发 1 次协同火伤（攻击力+生命值上限倍率）并产生 1 颗火微粒 | [build_effects](../../src/gi_simulator/skills/dehya/mechanics.py) |
| `character:dehya.skill_recast`<br>熔铁流狱 · 剑域炽焰 | build_effects | 净焰剑狱存在期间首次再次施放战技 | 收回净焰剑狱并造成火元素范围伤害，随后重新放置继承剩余时间（额外延长 0.4 秒）的领域 | [build_effects](../../src/gi_simulator/skills/dehya/mechanics.py) |
| `character:dehya.redmanes_blood`<br>赤鬃之血 | on_health_events | 领域内当前场上角色受到外部伤害且赤鬃之血未达 200% 生命上限时 | 按战技等级消解部分伤害转入赤鬃之血，由迪希雅在 10 秒内分摊承受 | [mitigate_damage](../../src/gi_simulator/skills/dehya/mechanics.py) |
| `character:dehya.burst`<br>炎啸狮子咬 | build_effects | 施放元素爆发 | 收回净焰剑狱并在 105 帧前摇后进入持续 4.1 秒的炽炎狮子状态，连续挥出炽鬃拳（攻击力+生命值上限倍率），结束时施放焚落踢并重新放置领域；期间普攻/战技触发炎咆连打加速挥拳 | [build_effects](../../src/gi_simulator/skills/dehya/mechanics.py) |
| `character:dehya.a1`<br>不吝佑助 | build_effects | 突破 1 以上，通过剑域炽焰或炎啸狮子咬回收净焰剑狱 | 6 秒内来自赤鬃之血的伤害降低 60%（每 2 秒至多触发一次）；施放净焰昂藏后 9 秒内赋予全队熔金铸躯状态 | [trigger_a1_reduction](../../src/gi_simulator/skills/dehya/mechanics.py) |
| `character:dehya.a4`<br>崇诚之真 | on_health_events | 突破 4 以上，迪希雅生命值低于 40% | 立即恢复 20% 生命值上限，并在接下来 10 秒内每 2 秒恢复 6% 生命值上限（每 20 秒至多触发一次） | [trigger_a4_heal](../../src/gi_simulator/skills/dehya/mechanics.py) |
| `character:dehya.c1`<br>皎洁之火铓辉灿漫 | buffs | 解锁 1 命 | 生命值上限提升 20%；熔铁流狱伤害提高 3.6% 生命值上限，炎啸狮子咬伤害提高 6% 生命值上限 | [collect_buffs](../../src/gi_simulator/skills/dehya/mechanics.py) |
| `character:dehya.c2`<br>净沙利刃明映万乘 | build_effects | 解锁 2 命 | 剑域炽焰重放的领域持续时间延长 6 秒；领域内当前场上角色受击时下次协同攻击伤害提升 50% | [build_effects](../../src/gi_simulator/skills/dehya/mechanics.py) |
| `character:dehya.c4`<br>服膺誓禁恪守无失 | after_hit | 解锁 4 命，炽鬃拳或焚落踢命中敌人 | 恢复 1.5 点元素能量并恢复 2.5% 生命值上限，每 0.2 秒至多触发一次 | [after_hit](../../src/gi_simulator/skills/dehya/mechanics.py) |
| `character:dehya.c6`<br>燎燃利爪裂帛斫金 | before_hit | 解锁 6 命 | 炎啸狮子咬暴击率提升 10%；炽鬃拳暴击后使爆发暴伤提升 15% 且持续时间延长 0.5 秒（0.2 秒冷却，至多 4 层 +60% 暴伤与 +2 秒） | [after_hit](../../src/gi_simulator/skills/dehya/mechanics.py) |

# character:travelerhydro 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:travelerhydro.basic_attacks`<br>异邦激流 | action | 施放普攻、重击或下落攻击 | 5 段普攻、2 段重击（空与荧倍率与帧数不同）及下落攻击；共用标准附着冷却 | [build_effects](../../src/gi_simulator/skills/traveler_hydro/mechanics.py) |
| `character:travelerhydro.skill`<br>水纹剑 | action / battle | 点按（skill）或长按（skill_hold，hold_ticks=0..22、travel 默认 6） | 点按或 hold_ticks=0 仅释放喷发激流；长按第 54 帧起每 15 帧发射露滴（0 帧快照、+1 帧命中，ICD 组 TravelerDewdrop 90 帧 1,0×7），结束时释放喷发激流并产 3 枚水微粒（33% 概率 4 枚） | [build_effects](../../src/gi_simulator/skills/traveler_hydro/mechanics.py) |
| `character:travelerhydro.suffusion`<br>充盈 | action / before_hit / battle | 长按水纹剑发射露滴时，生命值高于 50% 且每 0.9 秒一次 | 消耗 4% 生命值上限，使该枚露滴附加基于生命值上限的伤害（10 级 1.152%） | [apply_suffusion_drain](../../src/gi_simulator/skills/traveler_hydro/mechanics.py) |
| `character:travelerhydro.spiritbreath_thorn`<br>灵息之刺 | action / battle | 释放喷发激流后，9 秒限频 | 造成具有芒性的水元素伤害（0 单位元素量） | [build_effects](../../src/gi_simulator/skills/traveler_hydro/mechanics.py) |
| `character:travelerhydro.burst`<br>扬水制流 | action / battle | 施放元素爆发，施放时锁定面板 | 每 30 帧造成水元素伤害，持续 8 段（二命 14 段）；ICD 组 TravelerBurst（480 帧，序列 1,0,0,0,1,0,0,0,1,0,0,0） | [build_effects](../../src/gi_simulator/skills/traveler_hydro/mechanics.py) |
| `character:travelerhydro.a1`<br>无染的澈水 | battle | 突破等级 >= 1，长按露滴命中敌人（1 秒限频，每次施放至多 4 枚）；旅行者冲刺（pickup_droplets）拾取 | 生成源水之滴（与那维莱特、希格雯共用）；每拾取 1 枚恢复旅行者 7% 生命值上限 | [pickup_droplets](../../src/gi_simulator/skills/traveler_hydro/mechanics.py) |
| `character:travelerhydro.a4`<br>澄明的净水 | before_hit / battle | 突破等级 >= 4，长按水纹剑期间通过充盈消耗了生命值 | 此次施放结束时的喷发激流伤害提高，提高值为消耗生命值总和的 45%（上限 5000） | [apply_hit_modifiers](../../src/gi_simulator/skills/traveler_hydro/mechanics.py) |
| `character:travelerhydro.c1`<br>微澜的湖水 | battle | 解锁一命且突破等级 >= 1，旅行者拾取源水之滴 | 每枚源水之滴恢复 2 点元素能量 | [pickup_droplets](../../src/gi_simulator/skills/traveler_hydro/mechanics.py) |
| `character:travelerhydro.c2`<br>潺涓的碧水 | action / battle | 解锁二命 | 浮水泡沫持续时间延长 3 秒（总计 14 段攻击） | [build_effects](../../src/gi_simulator/skills/traveler_hydro/mechanics.py) |
| `character:travelerhydro.c4`<br>倾落的迸水 | battle | 解锁四命，施放水纹剑期间 | 生成吸收量为生命值上限 10% 的水纹护盾（对水伤 250% 吸收），动作结束后 1 帧移除；露滴命中每 2 秒补满或重新生成 | [make_c4_shield_event](../../src/gi_simulator/skills/traveler_hydro/mechanics.py) |
| `character:travelerhydro.c6`<br>公义的潮水 | battle | 解锁六命且突破等级 >= 1，旅行者拾取源水之滴 | 为队伍中生命值百分比最低的角色恢复其生命值上限 6% 的生命值（受旅行者治疗加成影响） | [pickup_droplets](../../src/gi_simulator/skills/traveler_hydro/mechanics.py) |

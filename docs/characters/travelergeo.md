# character:travelergeo 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:travelergeo.basic_attacks`<br>异邦岩锋 | action | 施放普攻、重击或下落攻击 | 5 段普攻、2 段重击（空/荧第二段倍率不同）及下落攻击；与普攻共用标准附着冷却 | [build_effects](../../src/gi_simulator/skills/traveler_geo/mechanics.py) |
| `character:travelergeo.skill`<br>星陨剑 | action / battle | 施放点按（skill）或短长按（skill_hold），可传 no_meteorite=1 跳过生成荒星 | 第 24 帧锁面板造成 2 单位岩元素范围伤害（钝击），命中产 3 颗岩微粒（33% 概率 4 颗）；并在命中帧生成存在 30 秒的岩元素创造物荒星（最多同时存在 3 个，第 4 个生成时顶掉最早的） | [build_effects](../../src/gi_simulator/skills/traveler_geo/mechanics.py) |
| `character:travelergeo.burst`<br>岩潮叠嶂 | action / battle | 施放元素爆发，可传 hits（默认 4）与 construct_limit（默认 4） | 施放时锁面板引发 4 次震荡波（51+15*(i+1) 帧），每次造成 2 单位岩元素范围伤害（独立附着标签，钝击）；第 35 帧在外围生成存在 15 秒的 4 面岩嶂（不计入 3 个造物上限） | [build_effects](../../src/gi_simulator/skills/traveler_geo/mechanics.py) |
| `character:travelergeo.a1`<br>破碎的绝岩 | battle | 突破等级 >= 1 | 星陨剑的冷却时间减少 2 秒（8 秒降至 6 秒） | [battle_adapter](../../src/gi_simulator/skills/traveler_geo/battle.py) |
| `character:travelergeo.a4`<br>狂乱的崩岩 | action / battle | 突破等级 >= 4 且施放第 5 段普通攻击 | 施放后第 18 帧（空）/ 20 帧（荧）附带崩毁，造成 60% 攻击力的 1 单位岩元素普通攻击伤害（独立附着、钝击） | [build_effects](../../src/gi_simulator/skills/traveler_geo/mechanics.py) |
| `character:travelergeo.c1`<br>巍然的青岩 | buffs / battle | 解锁一命且场上存在岩潮叠嶂的岩嶂 | 岩嶂生成后每 1 秒检查一次（至多 15 次，六命 20 次），使当前场上角色暴击率提升 10%，持续 2 秒 | [c1_effect](../../src/gi_simulator/skills/traveler_geo/mechanics.py) |
| `character:travelergeo.c2`<br>不稳的熔岩 | action / battle | 解锁二命且荒星被摧毁（到期或被新荒星顶掉） | 再度发生爆炸，立即锁定面板并造成等同于星陨剑伤害的 2 单位岩元素范围伤害（与战技共用附着冷却） | [build_effects](../../src/gi_simulator/skills/traveler_geo/mechanics.py) |
| `character:travelergeo.c4`<br>险峻的重岩 | battle / resolved | 解锁四命且岩潮叠嶂震荡波命中敌人 | 每击中一名不同的敌人恢复 5 点元素能量，单次爆发至多恢复 25 点（单目标模型中至多恢复 5 点） | [battle_adapter](../../src/gi_simulator/skills/traveler_geo/battle.py) |
| `character:travelergeo.c6`<br>永世的磐岩 | battle | 解锁六命 | 岩潮叠嶂的岩嶂持续时间延长 5 秒（至 20 秒），星陨剑的荒星持续时间延长 10 秒（至 40 秒） | [battle_adapter](../../src/gi_simulator/skills/traveler_geo/battle.py) |

# character:diona 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:diona.aimed_shot`<br>瞄准射击 | build_effects / battle_adapter | 进行未蓄力（hold=0）或满蓄力（hold=1）瞄准射击 | 造成物理（hold=0）或 1U 冰元素（hold=1，标准 ICD）重击伤害 | [build_effects](../../src/gi_simulator/skills/diona/mechanics.py) |
| `character:diona.skill`<br>猫爪冻冻 | build_effects / battle_adapter | 点按（2 只）或长按（5 只）施放元素战技，猫爪命中敌人 | 第 0 帧锁定面板造成 1U 冰元素战技伤害（标准 ICD）；每只猫爪命中 80% 概率产 1 颗冰元素微粒、生成或延长基于生命值上限的冰元素护盾（长按吸收量提高 75%）并附着短暂自身冰元素 | [build_effects](../../src/gi_simulator/skills/diona/mechanics.py) |
| `character:diona.burst`<br>最烈特调 | build_effects / battle_adapter | 施放元素爆发，并在第 58 帧展开冰气酒雾领域（持续至第 778 帧） | 第 0 帧锁定面板造成初始 1U 冰元素爆发伤害，之后第 178～778 帧每 2 秒共 6 次造成领域 1U 冰元素爆发伤害（共用标准 ICD）并治疗当前场上角色 | [build_effects](../../src/gi_simulator/skills/diona/mechanics.py) |
| `character:diona.a1`<br>猫尾隐藏菜单（突破一） | documentation_only | 处于猫爪冻冻护盾保护下 | 移动速度提升 10%、体力消耗降低 10%（移速与体力不模拟） | [build_effects](../../src/gi_simulator/skills/diona/mechanics.py) |
| `character:diona.a4`<br>滑稽百出的醉相（突破四） | documentation_only | 敌人进入最烈特调领域 | 攻击力降低 10%，持续 15 秒（敌人伤害输出不模拟） | [build_effects](../../src/gi_simulator/skills/diona/mechanics.py) |
| `character:diona.c1`<br>特调的余韵（一命） | battle_adapter | 解锁一命且最烈特调领域效果结束（第 778 帧） | 为迪奥娜恢复 15 点元素能量（不受元素充能效率影响） | [battle_adapter](../../src/gi_simulator/skills/diona/battle.py) |
| `character:diona.c2`<br>猫爪冰摇（二命） | before_hit / build_effects | 解锁二命 | 猫爪冻冻造成的伤害提高 15%，护盾吸收量提高 15%（联机其他角色 50% 护盾不模拟） | [before_hit](../../src/gi_simulator/skills/diona/mechanics.py) |
| `character:diona.c4`<br>「酒业杀手」（四命） | battle_adapter | 解锁四命且处于最烈特调领域内进行满蓄力瞄准射击 | 蓄力出手帧由 86 帧缩短至 50 帧（总动作帧 94 → 58） | [battle_adapter](../../src/gi_simulator/skills/diona/battle.py) |
| `character:diona.c6`<br>猫尾打烊之时（六命） | battle_adapter / build_effects | 解锁六命且当前场上角色处于最烈特调领域内（每 0.5 秒检查，持续 2 秒） | 当前生命值 > 50% 时元素精通提升 200；≤ 50% 时受治疗加成提升 30% | [battle_adapter](../../src/gi_simulator/skills/diona/battle.py) |

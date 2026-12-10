# character:cyno 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:cyno.skill`<br>秘仪·律渊渡魂 | action | 施放元素战技 | 常态造成雷元素战技伤害；启途誓使状态下转而施展「冥祭」，延长启途誓使 4 秒（至多 2 次） | [build_effects](../../src/gi_simulator/skills/cyno/mechanics.py) |
| `character:cyno.burst`<br>圣仪·煟煌随狼行 | action / buffs | 施放元素爆发 | 进入「启途誓使」状态（基础 10 秒，至多延至 18 秒，退场解除）：元素精通 +100，普攻/重击/下落转为不可覆盖的雷元素伤害与爆发倍率 | [build_effects](../../src/gi_simulator/skills/cyno/mechanics.py) |
| `character:cyno.a1`<br>落羽的裁择 | action / before_hit | 突破一，启途誓使期间间歇进入「末途真眼」时施放战技 | 触发「裁定」：本次冥祭伤害 +35%，并发射 3 道 100% 攻击力的渡荒之雷（视为战技伤害） | [apply_hit_modifiers](../../src/gi_simulator/skills/cyno/mechanics.py) |
| `character:cyno.a4`<br>九弓的执命 | before_hit | 突破四 | 启途誓使普攻附加元素精通 150% 的基础伤害；渡荒之雷附加元素精通 250% 的基础伤害 | [apply_hit_modifiers](../../src/gi_simulator/skills/cyno/mechanics.py) |
| `character:cyno.c1`<br>立仪·俯览昼冥 | action / battle | 一命（需突破一），施放元素爆发或触发「裁定」 | 普通攻击攻速 +20%，持续 10 秒；只作用于在上一段普通攻击动画内开始的下一段普通攻击（gcsim 的普通攻击状态，首段不加速） | [attack_speed](../../src/gi_simulator/skills/cyno/battle.py) |
| `character:cyno.c2`<br>令仪·引谒归灵 | after_hit / buffs | 二命，普通攻击命中敌人（0.1 秒一次） | 雷元素伤害加成 +10%，持续 4 秒，至多 5 层 | [after_hit](../../src/gi_simulator/skills/cyno/mechanics.py) |
| `character:cyno.c4`<br>巡仪·蒇护禁罔 | on_event | 四命，启途誓使期间触发感电/月感电/超导/星超导/超载/原激化/超激化/超绽放/雷扩散 | 为除赛诺外所有队友恢复 3 点元素能量，每次爆发至多 5 次 | [on_event](../../src/gi_simulator/skills/cyno/mechanics.py) |
| `character:cyno.c6`<br>羽仪·裁落钧衡 | after_hit | 六命（需突破一），施放爆发或触发「裁定」获得 4 层「豺祭」（至多 8 层，8 秒，退场/结束移除） | 普攻命中消耗 1 层发射 1 道渡荒之雷（0.4 秒一次） | [after_hit](../../src/gi_simulator/skills/cyno/mechanics.py) |
| `character:cyno.revelation`<br>启示·律渊渡魂与渡荒之雷 | action / before_hit | 启示版（revelation）：非启途誓使时施放战技；或处于辉映·星超导时触发渡荒之雷 | 战技使赛诺进入 6.32 秒（379 帧）启途誓使（不可延长）；辉映·星超导下渡荒之雷改为 200% 攻击力 + 600% 精通的直接星超导伤害 | [build_effects](../../src/gi_simulator/skills/cyno/mechanics.py) |
| `character:cyno.c1_revelation`<br>立仪·俯览昼冥·启示 | action / buffs / battle | 启示版、一命，处于辉映·星超导进入启途誓使 | 获得「并肩而起」（元素精通 +200）；切人时将剩余时间转移给新前台角色 | [collect_buffs](../../src/gi_simulator/skills/cyno/mechanics.py) |
| `character:cyno.c2_revelation`<br>令仪·引谒归灵·启示 | after_hit / buffs | 启示版、二命，持有「并肩而起」的角色普攻或重击命中（0.1 秒一次） | 持有者的直接星超导伤害 +16%，至多 5 层，随「并肩而起」持续 | [after_hit](../../src/gi_simulator/skills/cyno/mechanics.py) |
| `character:cyno.c4_revelation`<br>巡仪·蒇护禁罔·启示 | on_event | 启示版、四命，持有「并肩而起」的队友触发相关反应（18 秒一次） | 为赛诺恢复 20 点元素能量 | [on_event](../../src/gi_simulator/skills/cyno/mechanics.py) |

# character:varesa 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:varesa.skill`<br>夜虹逐跃与逐击 | action | 施放元素战技 | 突进造成具有夜魂性质的雷伤，获得 20 点夜魂值与 5 秒「逐击」（普攻转为无体力消耗的快速重击，可迅速衔接高空下落攻击）；拥有 2 次充能，长按突驰烈进未实现 | [build_effects](../../src/gi_simulator/skills/varesa/mechanics.py) |
| `character:varesa.fiery_passion`<br>炽热激情与夜魂加持 | action | 下落攻击获得 25 点夜魂值达到上限 40 点，或施放元素爆发「闪烈降临！」 | 进入 15 秒炽热激情（夜魂加持）并获得 1 次不产球的免费短按战技，强化普攻、重击、下落、战技与爆发；炽热激情下落攻击消耗全部夜魂值，并在动作结束后（若未接元素爆发）退出炽热激情 | [build_effects](../../src/gi_simulator/skills/varesa/mechanics.py) |
| `character:varesa.apex_drive`<br>极限驱动与大火山崩落 | action | 炽热激情状态下进行下落攻击（或解锁 2 命时任意下落攻击） | 进入持续 140 帧的极限驱动状态，可无视冷却并仅消耗 30 点能量施放「闪烈降临·大火山崩落」（伤害视为下落攻击）；施放战技或大火山崩落命中时结束 | [build_effects](../../src/gi_simulator/skills/varesa/mechanics.py) |
| `character:varesa.a1`<br>连势，三重腾跃！ | before_hit | 解锁突破一，施放战技（1 命含大火山崩落）获得 5 秒「虹色坠击」 | 下落攻击坠地冲击额外造成 50% 攻击力伤害，炽热激情状态下改为 180% 攻击力伤害，命中敌人后解除 | [before_hit](../../src/gi_simulator/skills/varesa/mechanics.py) |
| `character:varesa.a4`<br>英雄，二度归来！ | on_event | 解锁突破四，队伍触发夜魂迸发 | 攻击力提升 35%，持续 12 秒，至多叠加 2 层且独立计时 | [on_event](../../src/gi_simulator/skills/varesa/mechanics.py) |
| `character:varesa.c1`<br>终始不熄的热诚 | before_hit | 解锁 1 命且突破一已解锁 | 施放大火山崩落也获得「虹色坠击」，且虹色坠击始终按 180% 攻击力加成（突驰烈进消耗降低未实现） | [before_hit](../../src/gi_simulator/skills/varesa/mechanics.py) |
| `character:varesa.c2`<br>逾越天光的极限 | after_hit | 解锁 2 命 | 任意下落攻击后进入极限驱动状态；坠地冲击命中敌人时恢复 11.5 点元素能量 | [after_hit](../../src/gi_simulator/skills/varesa/mechanics.py) |
| `character:varesa.c4`<br>直面前路的勇气 | before_hit | 解锁 4 命，施放元素爆发时按是否处于炽热激情或极限驱动分支 | 不处于时获得 15 秒「精进勇猛」，使下次坠地冲击提高 500% 攻击力（上限 20000）的伤害；处于时本次元素爆发（含大火山崩落）伤害提升 100% | [before_hit](../../src/gi_simulator/skills/varesa/mechanics.py) |
| `character:varesa.c6`<br>正义英雄的凯旋 | before_hit | 解锁 6 命 | 进入极限驱动状态恢复 30 点元素能量；下落攻击坠地冲击与元素爆发暴击率 +10%、暴击伤害 +100%（长按/突驰烈进回满夜魂未实现） | [before_hit](../../src/gi_simulator/skills/varesa/mechanics.py) |

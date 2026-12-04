# character:amber 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:amber.aimed_shot`<br>瞄准射击与一命二连射 | build_effects / battle_adapter | 进行未蓄力或满蓄力瞄准射击（非引爆兔兔伯爵） | 造成物理（hold=0）或 2U 火元素（hold=1）重击伤害；解锁一命时 9 帧后额外发射 1 支造成 20% 原伤害的箭矢 | [build_effects](../../src/gi_simulator/skills/amber/mechanics.py) |
| `character:amber.bunny`<br>爆弹玩偶（兔兔伯爵） | battle_adapter / resolved | 施放元素战技，45 + hold 帧后召唤兔兔伯爵，持续 484 帧或被手动引爆 | 结束时在创建帧锁定的面板下引爆，造成 2U 火元素钝击战技伤害，命中敌人产生 4 个火元素微粒 | [battle_adapter](../../src/gi_simulator/skills/amber/battle.py) |
| `character:amber.c2`<br>一触即发（二命） | before_hit / battle_adapter | 解锁二命且使用满蓄力瞄准射击（bunny=1）或蓄力射击触发超载命中兔兔伯爵 | 直接引爆兔兔伯爵，使其爆炸伤害提高 200% | [before_hit](../../src/gi_simulator/skills/amber/mechanics.py) |
| `character:amber.burst`<br>箭雨 | build_effects | 施放元素爆发 | 按施放时锁定的面板连续降下 18 段 1U 火元素爆发伤害（1 秒 / 3 命中附着冷却） | [build_effects](../../src/gi_simulator/skills/amber/mechanics.py) |
| `character:amber.a1`<br>百发百中！（突破一） | before_hit | 角色突破等级 ≥ 1 且箭雨命中敌人 | 箭雨暴击率提高 10%（范围扩大 30% 在单目标战斗中无额外伤害差异） | [before_hit](../../src/gi_simulator/skills/amber/mechanics.py) |
| `character:amber.a4`<br>压制射击（突破四） | after_hit | 角色突破等级 ≥ 4 且主瞄准箭矢命中弱点（weakspot=1） | 安柏攻击力提高 15%，持续 10 秒 | [after_hit](../../src/gi_simulator/skills/amber/mechanics.py) |
| `character:amber.c4`<br>才不是普通的布偶（四命） | battle_adapter | 解锁四命 | 爆弹玩偶冷却时间减少 20%（15 秒 → 12 秒）并增加 1 次可使用次数 | [battle_adapter](../../src/gi_simulator/skills/amber/battle.py) |
| `character:amber.c6`<br>疾如野火（六命） | build_effects | 解锁六命并施放箭雨 | 队伍中所有角色攻击力提高 15%，持续 10 秒（移速提升不模拟） | [build_effects](../../src/gi_simulator/skills/amber/mechanics.py) |

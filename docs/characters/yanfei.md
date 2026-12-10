# character:yanfei 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:yanfei.normal_attack`<br>火漆制印·普通攻击与丹火印 | action / after_hit | 烟绯在前台时普通攻击命中敌人 | 赋予 1 枚丹火印（上限 3 枚，6 命 4 枚），刷新持续时间 10 秒；退场时清除。 | [after_hit](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.charged_attack`<br>火漆制印·重击 | action | 施放重击 | 消耗全部丹火印，按层数（0~4）选用对应倍率造成火元素范围伤害；连续动作衔接时缩短 16 帧前摇。体力消耗降低不模拟。 | [cast_charged_attack](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.skill`<br>丹书立约 | action / after_hit | 施放元素战技并命中敌人 | 第 0 帧锁面板、第 32 帧造成火元素范围伤害，命中后赋予最大数量丹火印并产出 3 颗火元素微粒。 | [cast_skill](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.burst`<br>凭此结契 | action / buffs / periodic | 施放元素爆发 | 第 0 帧锁面板、第 24 帧造成火元素范围伤害并赋予最大数量丹火印；开启持续 15 秒的「灼灼」状态，提高重击伤害并每 1 秒赋予 1 枚丹火印；退场时移除。 | [cast_burst](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.a1`<br>关联条款 | action / buffs | 解锁突破一，重击消耗丹火印 | 每消耗 1 枚丹火印提高 5% 火元素伤害加成，持续 6 秒；再次施放重击时移除原有效果并重新计算。 | [collect_buffs](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.a4`<br>法兽灼眼 | after_hit | 解锁突破四，烟绯前台重击造成暴击 | 10 帧后额外造成一次 80% 攻击力的火元素范围伤害（视为重击伤害，独立附着）。 | [after_hit](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.a3`<br>博闻强记 | not_modeled | 解锁探索天赋 | 在小地图上显示璃月区域特产位置，战斗模拟不涉及。 | [build_effects](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.c1`<br>占理不饶人 | not_modeled | 解锁 1 命 | 咏唱抗打断与额外降低 10% 重击体力消耗；体力和抗打断在战斗模拟中不建模。 | [build_effects](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.c2`<br>最终解释权 | buffs | 解锁 2 命且敌人生命值低于 50%（显式输入 enemy_below_half_hp） | 重击暴击率提高 20%。按帧战斗无敌人血量变化，默认不触发。 | [collect_buffs](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.c3`<br>真火炼宝印 | talent_upgrade | 解锁 3 命 | 丹书立约技能等级提高 3 级。 | [cast_skill](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.c4`<br>丹书金铁券 | action | 解锁 4 命并施放元素爆发 | 生成吸收量等于生命值上限 45% 的火元素护盾，持续 15 秒（对火元素伤害 250% 吸收）。 | [cast_burst](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.c5`<br>遵法切结书 | talent_upgrade | 解锁 5 命 | 凭此结契技能等级提高 3 级。 | [cast_burst](../../src/gi_simulator/skills/yanfei/mechanics.py) |
| `character:yanfei.c6`<br>是额外条款 | state | 解锁 6 命 | 丹火印上限增加 1 枚（至 4 枚）。 | [max_seals](../../src/gi_simulator/skills/yanfei/mechanics.py) |

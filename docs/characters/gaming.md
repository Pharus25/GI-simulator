# character:gaming 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:gaming.skill`<br>瑞兽登高楼 | action / after_hit | 施放元素战技跃起后立即施放下落攻击，转化为火元素「下落攻击·踏云献瑞」 | 造成火元素下落攻击伤害（无法被附魔覆盖），命中后产 2 颗火微粒（3 秒冷却），落地后消耗 15% 最大生命值（至多降至 10%） | [build_effects](../../src/gi_simulator/skills/gaming/mechanics.py) |
| `character:gaming.burst`<br>璨焰金猊舞 | action | 施放元素爆发，第 36 帧进入「舞兽态势」并恢复 30% 最大生命值、施加短暂火附着；第 60 帧砸击命中；第 61 帧唤出「猊兽·文仔」 | 舞兽态势持续 12 秒（退场解除）；期间踏云献瑞落地且生命值高于 50% 时再次唤出文仔；文仔会合时（在场）刷新战技冷却 | [build_effects](../../src/gi_simulator/skills/gaming/mechanics.py) |
| `character:gaming.a1`<br>舞起升平 | after_hit / periodic | 解锁突破一且踏云献瑞命中敌人 | 每 0.2 秒恢复 1.5% 最大生命值，持续 0.8 秒（共 4 次） | [on_charmed_cloudstrider_hit](../../src/gi_simulator/skills/gaming/mechanics.py) |
| `character:gaming.a4_heal`<br>祥烟瑞气（受治疗） | buffs | 解锁突破四且当前生命值低于 50% | 获得 20% 受治疗加成 | [collect_buffs](../../src/gi_simulator/skills/gaming/mechanics.py) |
| `character:gaming.a4_dmg`<br>祥烟瑞气（增伤） | before_hit | 解锁突破四且当前生命值不低于 50% | 下落攻击·踏云献瑞造成的伤害提升 20% | [apply_hit_modifiers](../../src/gi_simulator/skills/gaming/mechanics.py) |
| `character:gaming.passive3`<br>醒兽锐行 | not_modeled | 大世界白天移动速度加成 | 移速/大世界类天赋，战斗模型不模拟 | [build_effects](../../src/gi_simulator/skills/gaming/mechanics.py) |
| `character:gaming.c1`<br>通明庇佑 | battle / action | 解锁一命且猊兽·文仔成功与嘉明会合 | 为嘉明恢复 15% 最大生命值 | [link_man_chai](../../src/gi_simulator/skills/gaming/mechanics.py) |
| `character:gaming.c2`<br>步踏梅花 | on_health_events / buffs | 解锁二命且嘉明受到的治疗溢出 | 攻击力提升 20%，持续 5 秒 | [on_health_events](../../src/gi_simulator/skills/gaming/mechanics.py) |
| `character:gaming.c4`<br>云里翻山 | after_hit | 解锁四命且踏云献瑞命中敌人（0.2 秒冷却） | 恢复 2 点元素能量 | [on_charmed_cloudstrider_hit](../../src/gi_simulator/skills/gaming/mechanics.py) |
| `character:gaming.c6`<br>百兽俱驯 | before_hit | 解锁六命且造成下落攻击·踏云献瑞伤害 | 暴击率提升 20%，暴击伤害提升 40%（攻击范围提升在单目标模型中不模拟） | [apply_hit_modifiers](../../src/gi_simulator/skills/gaming/mechanics.py) |

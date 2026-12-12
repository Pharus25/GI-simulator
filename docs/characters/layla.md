# character:layla 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:layla.normal_attack`<br>熠辉轨度剑 | build_effects | 施放普通攻击、重击或下落攻击 | 造成物理伤害；重击两段与普攻共用附着冷却；gcsim 无下落帧表，下落帧数参考同类单手剑角色。 | [build_effects](../../src/gi_simulator/skills/layla/mechanics.py) |
| `character:layla.skill_shield`<br>垂裳端凝之夜 · 安眠帷幕护盾 | build_effects | 施放元素战技 | 施放时锁定面板并在第 32 帧造成冰元素范围伤害（无 ICD）；第 19 帧展开 12 秒冰元素护盾并施加 0.1 秒自身冰附着，护盾已存在时仅刷新到期时间、不恢复剩余吸收量，同时重启晚星周期计时。 | [skill_effects](../../src/gi_simulator/skills/layla/mechanics.py) |
| `character:layla.night_stars`<br>晚星与飞星 | battle | 安眠帷幕护盾存在且未在发射飞星 | 每 1.5 秒产生 1 枚晚星，任意队员施放战技产生 2 枚（共用 0.3 秒限频），星光弹命中产生 1 枚（0.5 秒限频），至多 4 枚；满 4 枚后依次发射 4 枚飞星，每轮首次命中产 1 枚冰微粒（33% 概率 2 枚，双 3.5 秒交替限频）。 | [battle_adapter](../../src/gi_simulator/skills/layla/battle.py) |
| `character:layla.a1_deep_sleep`<br>如光骤现 | buffs | 突破 1 级且安眠帷幕护盾存在 | 每获得 1 枚晚星使受护盾庇护的当前场上角色获得 6% 护盾强效，至多 4 层，护盾消失时清空；按本地描述计入实际获得的晚星数，已满 4 星时不叠加。 | [collect_buffs](../../src/gi_simulator/skills/layla/mechanics.py) |
| `character:layla.a4_sweet_slumber`<br>勿扰沉眠 | before_hit | 突破 4 级且飞星命中 | 飞星基础伤害提高莱依拉生命值上限的 1.5%，在飞星发射帧取值。 | [before_hit](../../src/gi_simulator/skills/layla/mechanics.py) |
| `character:layla.burst`<br>星流摇床之梦 | build_effects | 施放元素爆发 | 施放时消耗 40 能量（第 6 帧）并锁定生命值上限倍率；第 36 帧起每 90 帧索敌一次（共 8 次），索敌后 56 帧发射并锁面板、78 帧命中（默认飞行 22 帧），退场后仍继续。 | [burst_effects](../../src/gi_simulator/skills/layla/mechanics.py) |
| `character:layla.c1`<br>寐领围垣 | build_effects | 解锁第 1 命座 | 安眠帷幕护盾伤害吸收量提高 20%；联机时为不处于帷幕庇护下的队员生成 35% 护盾，单人队伍中帷幕始终保护场上角色故不模拟。 | [compute_shield_absorption](../../src/gi_simulator/skills/layla/mechanics.py) |
| `character:layla.c2`<br>归芒携信 | after_hit | 解锁第 2 命座且飞星命中敌人 | 每枚飞星命中为莱依拉恢复 1 点元素能量。 | [after_hit](../../src/gi_simulator/skills/layla/mechanics.py) |
| `character:layla.c3`<br>长宵宣秘 | definition | 解锁第 3 命座 | 「垂裳端凝之夜」技能等级提高 3 级。 | [build_effects](../../src/gi_simulator/skills/layla/mechanics.py) |
| `character:layla.c4`<br>星示昭明 | before_hit | 解锁第 4 命座，一轮飞星开始发射时赋予全队启明（3 秒） | 普通攻击与重击命中时基础伤害提高莱依拉实时生命值上限的 5%（命中时读取），造成伤害后 0.05 秒（3 帧）移除。 | [before_hit](../../src/gi_simulator/skills/layla/mechanics.py) |
| `character:layla.c5`<br>悬神系流 | definition | 解锁第 5 命座 | 「星流摇床之梦」技能等级提高 3 级。 | [build_effects](../../src/gi_simulator/skills/layla/mechanics.py) |
| `character:layla.c6`<br>曜光灵炬 | before_hit | 解锁第 6 命座 | 飞星与星光弹伤害提高 40%，产生晚星的间隔缩短 20%（90 帧缩短为 72 帧）。 | [before_hit](../../src/gi_simulator/skills/layla/mechanics.py) |

# character:charlotte 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:charlotte.spiritbreath_thorn`<br>始基力：芒性 · 灵息之刺 | battle | 重击命中后 30 帧，且距上次灵息之刺不少于 6 秒 | 降下灵息之刺造成具有芒性的冰元素范围伤害（视为重击伤害，0 元素量） | [battle_adapter](../../src/gi_simulator/skills/charlotte/battle.py) |
| `character:charlotte.skill_mark`<br>取景·冰点构图法 | action / battle | 点按（瞬时剪影，6 秒，4 次）或最大画幅长按（聚焦印象，12 秒，8 次）命中敌人 | 施加互斥印记并每 1.5 秒造成冰元素战技伤害（每次跳伤时读取面板）；重新施加替换旧印记并重置计时 | [apply_mark_after_hit](../../src/gi_simulator/skills/charlotte/mechanics.py) |
| `character:charlotte.burst_kamera`<br>定格·全方位确证 | action / battle | 施放元素爆发，第 0 帧锁定面板 | 第 53 帧造成 2U 冰元素伤害并治疗全队，之后 8 次（95～249 帧）造成冰元素伤害并治疗场上角色；伤害与治疗均使用施放时面板 | [build_effects](../../src/gi_simulator/skills/charlotte/mechanics.py) |
| `character:charlotte.a1`<br>冲击力瞬间 | not_simulated | 突破等级 >= 1，带有「聚焦印象」的敌人被击败时 | 减少战技冷却 2 秒（每 12 秒至多 4 次）；单目标模型不模拟敌人被击败 | [build_effects](../../src/gi_simulator/skills/charlotte/mechanics.py) |
| `character:charlotte.a4`<br>多样性调查 | buffs | 突破等级 >= 4，按队伍中除夏洛蒂外的枫丹与非枫丹角色数分别计算 | 每位其他枫丹角色提供 5% 治疗加成，每位非枫丹角色提供 5% 冰元素伤害加成（各自至多 15%） | [collect_buffs](../../src/gi_simulator/skills/charlotte/hooks.py) |
| `character:charlotte.c1`<br>以核实为约束 | battle / after_healing | 1 命，定格·全方位确证（含 6 命协同治疗）对角色进行治疗，且目标当前没有「核实」印记 | 施加 6 秒「核实」印记，立即并在第 2/4/6 秒为目标恢复夏洛蒂当前攻击力 80% 的生命值 | [battle_adapter](../../src/gi_simulator/skills/charlotte/battle.py) |
| `character:charlotte.c2`<br>以求真为职守 | after_hit | 2 命，取景·冰点构图法（点按或长按）命中 1/2/3+ 名敌人 | 夏洛蒂攻击力提升 10%/20%/30%，持续 12 秒 | [after_hit](../../src/gi_simulator/skills/charlotte/hooks.py) |
| `character:charlotte.c4`<br>以督促为责任 | before_hit / after_hit | 4 命，定格·全方位确证命中附有「瞬时剪影」或「聚焦印象」的敌人 | 该次伤害提升 10%（按本地描述不受 5 次限制），并为夏洛蒂恢复 2 点能量（20 秒内至多 5 次） | [before_hit](../../src/gi_simulator/skills/charlotte/hooks.py) |
| `character:charlotte.c6`<br>以有趣相关为要义 | battle | 6 命，当前场上角色的普攻/重击命中附有「聚焦印象」的敌人，6 秒至多一次 | 14 帧后协同造成 180% 攻击力冰元素伤害并治疗场上角色 42% 攻击力（视为元素爆发伤害与治疗，可触发 1 命） | [battle_adapter](../../src/gi_simulator/skills/charlotte/battle.py) |

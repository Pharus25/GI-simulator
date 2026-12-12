# character:ifa 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:ifa.skill_blessing`<br>空天疾护 · 夜魂加持 | action / battle adapter | 施放元素战技且不处于夜魂加持中；再次点按、冲刺消耗、夜魂值耗尽、长按战技下落落地或退场时结束 | 获得 80 点夜魂值并进入夜魂加持（每 6 帧消耗 0.8 点）；普攻与重击转为点按/长按「援护射击」发射秘药弹，命中产 4～5 颗风元素微粒（每次加持一次）并治疗全队；结束时进入 7.5 秒冷却并开放 26 帧低空下落窗口 | [build_effects](../../src/gi_simulator/skills/ifa/mechanics.py) |
| `character:ifa.skill_plunge`<br>空天疾护 · 夜魂下落 | action / battle adapter | 夜魂加持中长按施放元素战技 | 造成具有夜魂性质的风元素下落攻击伤害，第 39 帧落地结束夜魂加持并进入 7.5 秒冷却 | [build_effects](../../src/gi_simulator/skills/ifa/mechanics.py) |
| `character:ifa.burst_sedation`<br>复合镇静域 · 镇静标记 | action / battle adapter | 元素爆发命中时敌人带有火/水/雷/冰元素附着 | 按火 > 水 > 雷 > 冰优先级选定元素，38 帧后对敌人造成对应元素的具有夜魂性质的爆发伤害（2 秒内每 2 击附着一次）；四命固缚风场牵引延长不模拟 | [battle_adapter](../../src/gi_simulator/skills/ifa/battle.py) |
| `character:ifa.a1`<br>场中医者视野 | prepare_reaction_damage | 突破一且伊法处于夜魂加持中 | 按全队当前夜魂值总和获得「救援要义」（上限 150，命中时实时读取）：每点使全队扩散、感电伤害提高 1.5%，月感电、星扩散伤害提高 0.2% | [prepare_reaction_damage](../../src/gi_simulator/skills/ifa/mechanics.py) |
| `character:ifa.a4`<br>互助救援协议 | on_event / buffs | 突破四且队伍触发夜魂迸发 | 伊法元素精通提升 80 点，持续 10 秒 | [on_event](../../src/gi_simulator/skills/ifa/mechanics.py) |
| `character:ifa.c1`<br>藤典药剂的备制 | battle resolved | 解锁一命且「援护射击」秘药弹命中敌人（8 秒冷却） | 为伊法恢复 6 点元素能量 | [battle_adapter](../../src/gi_simulator/skills/ifa/battle.py) |
| `character:ifa.c2`<br>祈祷弹道的助灵 | prepare_reaction_damage | 解锁二命与突破一，且伊法处于夜魂加持中 | 全队夜魂值总和超过 60 的部分按 4 倍计入「救援要义」，且「救援要义」上限提升 50 点至 200 | [prepare_reaction_damage](../../src/gi_simulator/skills/ifa/mechanics.py) |
| `character:ifa.c4`<br>糜烂应体的置换 | action / buffs | 解锁四命并施放元素爆发 | 伊法元素精通提升 100 点，持续 15 秒 | [build_effects](../../src/gi_simulator/skills/ifa/mechanics.py) |
| `character:ifa.c6`<br>羽结所庇的诺言 | battle adapter / action | 解锁六命且长按进行「援护射击」 | 50% 几率追加一发 120% 攻击力的风元素秘药弹（视为普通攻击伤害，具有夜魂性质，共用援护射击附着冷却，不产球不治疗）并延长动作 11 帧 | [battle_adapter](../../src/gi_simulator/skills/ifa/battle.py) |

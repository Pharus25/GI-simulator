# character:venti 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:venti.skill`<br>高天之歌 | action / battle adapter | 点按（skill）或长按（skill_hold / skill[hold=1]）施放元素战技 | 第 0 帧锁面板造成 2U 风元素伤害（无附着冷却）；点按冷却 6 秒产 3 球，长按冷却 15 秒产 4 球 | [build_effects](../../src/gi_simulator/skills/venti/mechanics.py) |
| `character:venti.burst`<br>风神之诗 | action / battle adapter | 施放元素爆发 | 第 104 帧锁面板，第 106 帧起每 24 帧造成 20 次 1U 风元素持续伤害（1 秒/3 击附着冷却）；第 178 帧起每 18 帧检查火>水>雷>冰元素转化（至多一次），转化后每 24 帧额外造成 15 次 1U 对应元素附加伤害 | [build_effects](../../src/gi_simulator/skills/venti/mechanics.py) |
| `character:venti.a4`<br>暴风之眼 | battle adapter / explicit | 突破四，风神之诗效果结束（第 574 帧） | 为温迪恢复 15 点元素能量；若发生了元素转化，同时为队伍中对应元素的角色各恢复 15 点元素能量 | [a4_energy_events](../../src/gi_simulator/skills/venti/mechanics.py) |
| `character:venti.c1`<br>弦发的苍风 | action | 一命，施放瞄准射击或满蓄力瞄准射击 | 额外发射两枚分裂箭，各造成原本 33% 的伤害（共用瞄准附着冷却） | [build_effects](../../src/gi_simulator/skills/venti/mechanics.py) |
| `character:venti.c2`<br>眷恋的泠风 | after_hit | 二命，高天之歌命中敌人 | 敌人风元素抗性与物理抗性降低 12%，持续 10 秒（击飞滞空额外降抗不模拟，同 gcsim） | [after_hit](../../src/gi_simulator/skills/venti/mechanics.py) |
| `character:venti.c4`<br>自由的凛风 | buffs / battle adapter | 四命，温迪在场上获取元素晶球或元素微粒 | 温迪获得 25% 风元素伤害加成，持续 10 秒 | [collect_buffs](../../src/gi_simulator/skills/venti/mechanics.py) |
| `character:venti.c6`<br>抗争的暴风 | after_hit | 六命，风神之诗持续伤害或元素转化附加伤害命中敌人 | 敌人风元素抗性降低 20%，持续 10 秒；命中转化附加伤害时对应元素抗性同样降低 20%，持续 10 秒 | [after_hit](../../src/gi_simulator/skills/venti/mechanics.py) |

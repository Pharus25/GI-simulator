# character:gorou 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:gorou.banner`<br>大将旗指物 / 大将威仪 | build_effects / battle tick | 施放犬坂吠吠方圆阵（未处于大将威仪时）或兽牙逐突形胜战法后，按施放时队伍岩元素角色数判定档位 | 1/2/3 名及以上岩元素角色分别赋予「坚牢」（固定防御力提升）/「难破」（追加抗打断，不模拟）/「摧碎」（追加岩元素伤害加成），每 0.3 秒对当前场上角色刷新 2 秒 | [activate_skill_effects](../../src/gi_simulator/skills/gorou/mechanics.py) |
| `character:gorou.burst_collapse`<br>岩晶崩破与晶片吸引 | battle tick | 大将威仪持续期间每 1.5 秒一次 | 造成基于防御力的岩元素范围伤害，并拾取领域内 1 枚可拾取的结晶晶片 | [battle_adapter](../../src/gi_simulator/skills/gorou/battle.py) |
| `character:gorou.a1`<br>不畏风雨 | build_effects / battle sample_cast | 突破一以上，施放兽牙逐突形胜战法后 | 全队防御力提升 25%，持续 12 秒 | [a1_applied_effects](../../src/gi_simulator/skills/gorou/mechanics.py) |
| `character:gorou.a4`<br>报恩之守 | before_hit | 突破四以上，五郎造成战技或爆发伤害时 | 犬坂吠吠方圆阵技能伤害提高防御力的 156%；兽牙逐突形胜战法技能伤害与岩晶崩破伤害提高防御力的 15.6% | [before_hit](../../src/gi_simulator/skills/gorou/mechanics.py) |
| `character:gorou.c1`<br>犬奔·疾如风 | battle observe_hit | 一命以上，大将旗指物或大将威仪期间，除五郎外的当前场上角色造成岩元素伤害（每 10 秒至多一次） | 五郎元素战技冷却时间减少 2 秒 | [battle_adapter](../../src/gi_simulator/skills/gorou/battle.py) |
| `character:gorou.c2`<br>犬坐·稳如钟 | battle on_event | 二命以上，大将威仪持续期间，当前场上角色获取结晶晶片或触发月结晶反应（每 0.1 秒至多一次，至多 3 次） | 大将威仪持续时间延长 1 秒 | [battle_adapter](../../src/gi_simulator/skills/gorou/battle.py) |
| `character:gorou.c4`<br>犬舐·温如水 | battle tick | 四命以上，大将威仪具有「难破」或「摧碎」效果时每 1.5 秒一次 | 为当前场上角色恢复相当于五郎施放时防御力 50% 的生命值 | [c4_healing_effect](../../src/gi_simulator/skills/gorou/mechanics.py) |
| `character:gorou.c6`<br>犬勇·忠如山 | build_effects / battle sample_cast | 六命，施放犬坂吠吠方圆阵或兽牙逐突形胜战法后 | 依据领域等级（「坚牢」/「难破」/「摧碎」），全队岩元素伤害暴击伤害提高 10% / 20% / 40%，持续 12 秒，不叠加 | [c6_applied_effects](../../src/gi_simulator/skills/gorou/mechanics.py) |

# character:kukishinobu 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:kukishinobu.skill`<br>越祓雷草之轮 | action / after_hit | 施放元素战技 | 消耗 30% 当前生命值（不低于 20%），造成雷元素伤害并展开越祓草轮 | [skill_hp_cost](../../src/gi_simulator/skills/kukishinobu/mechanics.py) |
| `character:kukishinobu.ring`<br>越祓草轮 | periodic | 越祓草轮存在 | 每 1.5 秒造成雷元素战技伤害并治疗当前场上角色 | [ring_tick](../../src/gi_simulator/skills/kukishinobu/mechanics.py) |
| `character:kukishinobu.burst`<br>御咏鸣神刈山祭 | action | 施放元素爆发 | 按生命值上限的雷元素伤害 7 次；施放时生命值不高于 50% 为 12 次（锁面板） | [burst_hits](../../src/gi_simulator/skills/kukishinobu/mechanics.py) |
| `character:kukishinobu.a1`<br>破笼之志 | buffs | 突破一，久岐忍生命值不高于 50% | 治疗加成提升 15% | [collect_buffs](../../src/gi_simulator/skills/kukishinobu/mechanics.py) |
| `character:kukishinobu.a4`<br>安心之所 | before_hit / action | 突破四，越祓雷草之轮 | 伤害追加元素精通 25%，草轮治疗追加元素精通 75% | [apply_hit_modifiers](../../src/gi_simulator/skills/kukishinobu/mechanics.py) |
| `character:kukishinobu.c2`<br>割舍侥幸之心 | action | 二命 | 越祓草轮持续时间延长 3 秒 | [build_effects](../../src/gi_simulator/skills/kukishinobu/mechanics.py) |
| `character:kukishinobu.c4`<br>割舍封闭之心 | after_hit | 四命，越祓草轮期间当前场上角色普攻、重击或下落命中，5 秒一次 | 造成久岐忍生命值上限 9.7% 的雷元素伤害 | [after_hit](../../src/gi_simulator/skills/kukishinobu/mechanics.py) |
| `character:kukishinobu.c6`<br>割舍软弱之心 | on_health_events | 六命，生命值降至 25% 以下，60 秒一次 | 元素精通提升 150 点，持续 15 秒（免死部分不模拟） | [on_health_events](../../src/gi_simulator/skills/kukishinobu/mechanics.py) |
| `character:kukishinobu.expire`<br>久岐忍状态到期 | expiry | 越祓草轮、四命或六命限频结束 | 清除对应状态 | [expire_kuki](../../src/gi_simulator/skills/kukishinobu/mechanics.py) |
| `character:kukishinobu.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/kukishinobu/definition.py) |

# character:yaemiko 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:yaemiko.sakura`<br>杀生樱 | action / periodic | 施放元素战技（3 次可使用次数） | 留下一株杀生樱（至多 3 株，多出时摧毁最早的一株），存在 14 秒，间歇降下落雷；落雷位阶等于当时存在的杀生樱数量 | [sakura_tick](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.burst`<br>大密法·天狐显真 | action | 施放元素爆发 | 造成雷元素伤害，并摧毁所有杀生樱，每株降下一道天狐霆雷 | [build_effects](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.a1`<br>神篱之御荫 | battle | 突破一，施放天狐显真时每摧毁一株杀生樱 | 重置一次杀生樱的冷却 | [sample_cast](../../src/gi_simulator/skills/yaemiko/battle.py) |
| `character:yaemiko.a4`<br>启蜇之祝词 | buffs | 突破四 | 每点元素精通使杀生樱伤害提升 0.15% | [collect_buffs](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.c1`<br>野狐供真篇 | after_hit | 一命，天狐霆雷命中 | 为八重神子恢复 8 点元素能量 | [after_hit](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.c2`<br>望月吼哕声 | periodic | 二命 | 杀生樱初始位阶为贰阶，上限肆阶（攻击范围不模拟） | [sakura_level](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.c4`<br>绯樱引雷章 | after_hit | 四命，杀生樱落雷命中 | 队伍中所有角色雷元素伤害加成 +20%，持续 5 秒 | [after_hit](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.c6`<br>大杀生咒禁 | before_hit | 六命，杀生樱落雷 | 无视敌人 60% 的防御力 | [apply_hit_modifiers](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.revelation`<br>启示·杀生樱强化 | on_event / before_hit | 启示版（revelation）：队伍中的角色对敌人触发超导或星超导后 8 秒内的下一道落雷，2.5 秒一次 | 杀生樱存在时间延长 10 秒；强化落雷伤害提高八重神子攻击力的 80%（附加基础伤害） | [sakura_tick](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.revelation_stellar`<br>启示·星超导落雷 | after_hit | 启示版，强化落雷命中时八重神子处于辉映·星超导 | 12 帧后造成八重神子攻击力 200% 的雷元素星超导伤害（直接） | [after_hit](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.revelation_burst`<br>启示·天狐显真 | action | 启示版，施放元素爆发 | 按杀生樱数量降下天狐霆雷，但不摧毁杀生樱（突破一仍重置冷却） | [build_effects](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.a1_strike`<br>神篱之御荫·落雷 | battle | 启示版、突破一，已有 3 株杀生樱时施放战技 | 杀生樱出现 64 帧后额外落雷：攻击力 40% 的雷元素伤害；辉映·星超导时改为攻击力 50% 的星超导伤害（直接） | [sample_cast](../../src/gi_simulator/skills/yaemiko/battle.py) |
| `character:yaemiko.c1_revelation`<br>野狐供真篇·启示 | on_event / on_reaction_damage | 启示版、一命，八重神子触发超导或星超导，或造成星超导伤害 | 全队雷元素伤害加成 +50%、星超导伤害（直接）+50%，持续 10 秒，可刷新 | [grant_c1](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.c2_revelation`<br>望月吼哕声·启示 | buffs | 启示版、二命，存在杀生樱 | 八重神子与当前场上角色元素精通按落雷位阶 +60 / 90 / 120 / 200 | [collect_buffs](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.c4_revelation`<br>绯樱引雷章·启示 | buffs / after_hit | 启示版、四命 | 元素爆发伤害 +100%；落雷命中恢复 8 点元素能量（5 秒一次） | [after_hit](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.c6_revelation`<br>大杀生咒禁·启示 | buffs | 启示版、六命 | 八重神子的星超导伤害（直接）暴击伤害 +200% | [collect_buffs](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.expire`<br>杀生樱消失 | expiry | 杀生樱存在时间结束；启示的强化资格、限频与四命回能限频结束 | 移除该株杀生樱或结束对应状态 | [expire_yaemiko](../../src/gi_simulator/skills/yaemiko/mechanics.py) |
| `character:yaemiko.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/yaemiko/definition.py) |

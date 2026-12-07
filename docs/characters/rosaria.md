# character:rosaria 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:rosaria.skill`<br>噬罪的告解 | build_effects / battle_adapter | 施放元素战技 | 造成两段 1U 冰元素战技伤害（无附着冷却），第二段命中敌人产生 3 个冰元素微粒 | [build_effects](../../src/gi_simulator/skills/rosaria/mechanics.py) |
| `character:rosaria.burst`<br>终命的圣礼 | build_effects / battle_adapter | 施放元素爆发 | 造成两段 1U 冰元素爆发伤害，第 56 帧立起冰枪并锁定面板，每 2 秒造成 1U 冰元素爆发伤害（基础 8 秒共 4 跳，均无附着冷却） | [build_effects](../../src/gi_simulator/skills/rosaria/mechanics.py) |
| `character:rosaria.a1`<br>聆听忏悔的幽影（突破一） | after_hit | 角色突破等级 ≥ 1 且战技首段从敌人背后命中（nobehind != 1） | 罗莎莉亚自身暴击率提高 12%，持续 5 秒 | [after_hit](../../src/gi_simulator/skills/rosaria/mechanics.py) |
| `character:rosaria.a4`<br>暗中支援的黯色（突破四） | build_effects | 角色突破等级 ≥ 4 且施放终命的圣礼 | 基于罗莎莉亚自身非 Extra 暴击率的 15%，提高除自身外队伍中所有角色的暴击率，至多提高 15%，持续 10 秒 | [build_effects](../../src/gi_simulator/skills/rosaria/mechanics.py) |
| `character:rosaria.passive3`<br>夜行（固有天赋） | not_simulated | 夜间（18时至6时）在非秘境/深渊环境中 | 队伍中自己的角色移动速度提高 10%（移速不模拟） | [initialize_state](../../src/gi_simulator/skills/rosaria/mechanics.py) |
| `character:rosaria.c1`<br>罪之导引（一命） | after_hit / battle_adapter | 解锁一命且罗莎莉亚在前台攻击造成暴击 | 自身普通攻击伤害提高 10%（实时读取）、普通攻击速度提高 10%，持续 4 秒；攻速只作用于在上一段普通攻击动画内开始的下一段普通攻击（gcsim 的普通攻击状态，首段不加速） | [after_hit](../../src/gi_simulator/skills/rosaria/mechanics.py) |
| `character:rosaria.c2`<br>无福之地（二命） | build_effects / battle_adapter | 解锁二命 | 终命的圣礼创造的冰枪持续时间延长 4 秒（共 6 跳） | [battle_adapter](../../src/gi_simulator/skills/rosaria/battle.py) |
| `character:rosaria.c4`<br>苦痛恩典（四命） | after_hit | 解锁四命且罗莎莉亚在前台施放噬罪的告解造成暴击（每次施放至多 1 次） | 为罗莎莉亚自己恢复 5 点元素能量 | [after_hit](../../src/gi_simulator/skills/rosaria/mechanics.py) |
| `character:rosaria.c6`<br>代行裁判（六命） | after_hit | 解锁六命且终命的圣礼命中敌人 | 使敌人的物理抗性降低 20%，持续 10 秒 | [after_hit](../../src/gi_simulator/skills/rosaria/mechanics.py) |

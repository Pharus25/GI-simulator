# character:travelerelectro 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:travelerelectro.basic_attacks`<br>异邦惊雷 | action | 施放普攻、重击或下落攻击 | 5 段普攻、2 段重击及下落攻击；与普攻共用标准附着冷却（空 / 荧帧数与重击第二段倍率随版本区分） | [build_effects](../../src/gi_simulator/skills/traveler_electro/mechanics.py) |
| `character:travelerelectro.skill`<br>雷影剑 | action / battle | 施放雷影剑（hits=1~3，默认 1；清除已有丰穰勾玉） | 第 21 帧斩出迅捷雷影造成雷元素伤害（施放时锁面板，共用战技附着冷却），每道命中产 1 颗雷元素微粒并生成 1 枚丰穰勾玉（上限 2 枚）；延迟至少 107 帧后由当前场上角色一次全部拾取，按战技有效等级每枚恢复元素能量并在 6 秒内提供 +20% Extra 元素充能效率 | [build_effects](../../src/gi_simulator/skills/traveler_electro/mechanics.py) |
| `character:travelerelectro.burst`<br>雷轰电转 | action / observe_hit / battle | 施放雷轰电转（雷霆绕身持续 12 秒，从施放起算且不随顿帧延长） | 第 37 帧造成无附着冷却的雷元素范围伤害，并进入雷霆绕身状态（施放时锁旅行者面板）；当前场上角色普攻或重击命中后 1 帧召唤威光落雷（0.5 秒限频，不触发自身），命中时为当前场上角色恢复元素能量 | [build_effects](../../src/gi_simulator/skills/traveler_electro/mechanics.py) |
| `character:travelerelectro.a1`<br>转瞬的迅雷 | battle | 突破等级 >= 1 且其他角色拾取丰穰勾玉 | 每枚使雷影剑剩余冷却时间缩短 1.5 秒（90 帧） | [battle_adapter](../../src/gi_simulator/skills/traveler_electro/battle.py) |
| `character:travelerelectro.a4`<br>回响的轰雷 | action / battle | 突破等级 >= 4 且角色拾取丰穰勾玉 | 基于旅行者自身非 Extra 元素充能效率的 10%，额外提高丰穰勾玉提供的 Extra 元素充能效率 | [collect_amulets_effects](../../src/gi_simulator/skills/traveler_electro/mechanics.py) |
| `character:travelerelectro.c1`<br>丰穰的春雷 | action / battle | 解锁一命 | 雷影剑可生成的丰穰勾玉上限提升至 3 枚 | [cast_skill](../../src/gi_simulator/skills/traveler_electro/mechanics.py) |
| `character:travelerelectro.c2`<br>震怒的苍雷 | after_hit | 解锁二命且威光落雷命中敌人 | 使受击敌人的雷元素抗性降低 15%，持续 8 秒 | [after_hit](../../src/gi_simulator/skills/traveler_electro/mechanics.py) |
| `character:travelerelectro.c4`<br>难测的云雷 | action / battle | 解锁四命且拾取者拾取前元素能量低于 35% | 本次丰穰勾玉恢复的元素能量提高 100%（翻倍） | [collect_amulets_effects](../../src/gi_simulator/skills/traveler_electro/mechanics.py) |
| `character:travelerelectro.c6`<br>撼世的神雷 | before_hit / after_hit | 解锁六命，雷轰电转每引发 2 次威光落雷后的下一次（每第 3 次）威光落雷 | 该次威光落雷伤害变为原本的 200%，并在命中时为当前场上角色额外恢复 1 点元素能量 | [before_hit](../../src/gi_simulator/skills/traveler_electro/mechanics.py) |

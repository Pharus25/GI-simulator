# character:travelerpyro 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:travelerpyro.basic_attacks`<br>异邦烈焰 | action | 施放普攻、重击或下落攻击 | 5 段普攻、2 段重击（空与荧倍率与帧数不同）及下落攻击；与普攻共用标准附着冷却 | [build_effects](../../src/gi_simulator/skills/traveler_pyro/mechanics.py) |
| `character:travelerpyro.skill`<br>流火剑 | action / battle | 点按（第 19 帧）或长按（第 48 帧）进入夜魂加持，至多持续 12 秒，每 6 帧消耗 0.7 点夜魂值 | 点按获得/刷新 42 点夜魂值并唤出焰烈之槛（第 24 帧起每 66 帧攻击）；长按造成火元素夜魂伤害，获得/刷新 42 点夜魂值并唤出灼火之槛（当前场上角色对敌人造成非零非燃烧非扩散水伤害后 12 帧协同，3 秒限频）。两种槛各自独立标准附着冷却，共用 2.9 秒产 1 球限频；夜魂加持结束时清零并移除槛 | [build_effects](../../src/gi_simulator/skills/traveler_pyro/mechanics.py) |
| `character:travelerpyro.burst`<br>灼火燎原 | action / battle | 施放元素爆发灼火燎原 | 第 40 帧造成火元素夜魂范围伤害（无附着冷却），并从第 42 帧起以 52/59/59 帧间隔恢复 4 次 7 点夜魂值 | [build_effects](../../src/gi_simulator/skills/traveler_pyro/mechanics.py) |
| `character:travelerpyro.a1`<br>爁炎的真火 | note | 突破等级 >= 1 且拥有超过 20 点夜魂值 | 焰烈之槛与灼火之槛的攻击影响范围提升（单目标模拟下无伤害影响） | [build_effects](../../src/gi_simulator/skills/traveler_pyro/mechanics.py) |
| `character:travelerpyro.a4`<br>未烬的余火 | on_event | 突破等级 >= 4；当前场上处于槛中的角色触发火元素相关反应，或队伍触发夜魂迸发 | 火相关反应为旅行者恢复 5 点元素能量（12 秒限频）；夜魂迸发恢复 4 点元素能量 | [on_event](../../src/gi_simulator/skills/traveler_pyro/mechanics.py) |
| `character:travelerpyro.c1`<br>流光的星火 | before_hit | 一命，焰烈之槛或灼火之槛存在期间，当前场上角色造成伤害 | 伤害提升 6%；若当前场上角色处于夜魂加持状态，伤害额外提升 9%（命中时读取） | [before_hit](../../src/gi_simulator/skills/traveler_pyro/mechanics.py) |
| `character:travelerpyro.c2`<br>长明的烛火 | on_event | 二命，施放流火剑后 12 秒内，队伍中附近的角色触发火元素相关反应 | 为旅行者恢复 14 点夜魂值，每次施放流火剑至多触发 2 次（共 28 点） | [on_event](../../src/gi_simulator/skills/traveler_pyro/mechanics.py) |
| `character:travelerpyro.c4`<br>燎灼的烈火 | buffs | 四命，施放灼火燎原后 9 秒内 | 旅行者获得 20% 火元素伤害加成 | [collect_buffs](../../src/gi_simulator/skills/traveler_pyro/mechanics.py) |
| `character:travelerpyro.c6`<br>永燃的圣火 | action | 六命，处于夜魂加持状态下，旅行者施放普攻、重击或下落攻击 | 转为具有夜魂性质且不可被附魔覆盖的火元素伤害，且暴击伤害提升 40%（荧的重击使用独立附着冷却） | [build_effects](../../src/gi_simulator/skills/traveler_pyro/mechanics.py) |

# character:qiqi 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:qiqi.skill`<br>仙法·寒病鬼差 | action / battle adapter | 施放元素战技 | 造成 1U 冰元素伤害并召唤持续 15 秒的寒病鬼差（第 32 帧锁面板）；立即与每 4.5 秒治疗当前场上角色（共 4 次），并交替按 135/60 帧造成 9 次寒病鬼差冰元素伤害（与初始伤害共用附着冷却）；原版战技不产球 | [build_effects](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.skill_on_hit_heal`<br>寒病鬼差·命中治疗 | after_hit / battle adapter | 寒病鬼差存在期间，七七的普通攻击或重击命中敌人 | 基于寒病鬼差锁定面板时的攻击力与治疗加成，为全队恢复生命值 | [on_hit_heal_effect](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.burst`<br>仙法·救苦度厄 | action / battle adapter | 施放元素爆发 | 第 40 帧为敌人施加持续 15 秒的度厄真符，第 82 帧造成 2U 冰元素伤害 | [build_effects](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.talisman_heal`<br>度厄真符·受击治疗 | battle adapter / action | 处于度厄真符标记下的敌人受到伤害（间隔 61 帧，gcsim 同） | 基于七七当前攻击力与治疗加成，为造成伤害的角色恢复生命值 | [talisman_heal_effect](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.a1`<br>延命妙法 | on_event | 突破一，寒病鬼差存在期间当前场上角色触发元素反应 | 该角色受治疗加成提升 20%，持续 8 秒 | [on_event](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.a4`<br>玉签偶开 | after_hit / battle adapter | 突破四，七七的普通攻击或重击命中敌人（50% 几率，30 秒一次） | 为敌人施加持续 6 秒的度厄真符（不覆盖剩余时间不少于 6 秒的度厄真符） | [after_hit](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.c1`<br>寒苦回向 | after_hit | 一命，寒病鬼差周期伤害（启示版另含协同攻击）命中被度厄真符标记的敌人 | 为七七恢复 2 点元素能量 | [after_hit](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.c2`<br>冰寒蚀骨 | before_hit | 二命，七七的普通攻击或重击命中受冰元素或冻结影响的敌人 | 造成的伤害提升 15%（命中时判定） | [before_hit](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.revelation_skill`<br>仙法·寒病鬼差·启示 | battle adapter | 启示版（revelation），施放元素战技 | 冷却缩短为 15 秒；寒病鬼差周期伤害与协同攻击命中产 2 个冰元素微粒（6 秒一次） | [battle_adapter](../../src/gi_simulator/skills/qiqi/battle.py) |
| `character:qiqi.coordinated`<br>寒病鬼差·协同攻击 | battle adapter | 启示版，寒病鬼差存在期间当前场上角色的攻击命中敌人（每名角色 2.2 秒一次） | 1 帧后造成一次寒病鬼差冰元素伤害（与寒病鬼差共用附着冷却） | [battle_adapter](../../src/gi_simulator/skills/qiqi/battle.py) |
| `character:qiqi.radiance`<br>辉映·星耀 | buffs | 启示版，寒病鬼差存在且七七处于辉映·星超导 / 辉映·星扩散 | 全队超导与星超导伤害 / 冰扩散与星扩散伤害提升 50% | [collect_buffs](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.burst_stellar`<br>仙法·救苦度厄·星超导 | action | 启示版，施放元素爆发时处于辉映·星超导 | 与爆发伤害同帧追加一次冰元素星超导伤害（直接） | [build_effects](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.a4_revelation`<br>玉签偶开·启示 | battle adapter | 启示版、突破四，命中时处于辉映 | 必定施加度厄真符，冷却缩短为 15 秒 | [battle_adapter](../../src/gi_simulator/skills/qiqi/battle.py) |
| `character:qiqi.c1_revelation`<br>寒苦回向·启示 | battle adapter | 启示版、一命，处于辉映时寒病鬼差周期伤害或协同攻击命中敌人（6 秒一次） | 为七七恢复 6 点元素能量 | [battle_adapter](../../src/gi_simulator/skills/qiqi/battle.py) |
| `character:qiqi.c2_revelation`<br>冰寒蚀骨·启示 | buffs | 启示版、二命，七七处于辉映 | 七七攻击力提升 50% | [collect_buffs](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.c4_revelation`<br>天威压众·启示 | battle adapter | 启示版、四命，度厄真符的治疗触发 | 另为生命值百分比最低的角色恢复七七攻击力 180% 的生命值 | [c4_heal_effect](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.c6_revelation`<br>起死回骸·启示 | before_hit | 启示版、六命，施放爆发后 12 秒内（4 层），七七以外的当前场上角色造成星超导 / 星扩散伤害（直接） | 消耗 1 层，本次伤害增加七七攻击力的 600% | [before_hit](../../src/gi_simulator/skills/qiqi/mechanics.py) |

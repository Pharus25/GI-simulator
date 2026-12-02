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
| `character:qiqi.c1`<br>寒苦回向 | after_hit | 一命，寒病鬼差周期伤害命中被度厄真符标记的敌人 | 为七七恢复 2 点元素能量 | [after_hit](../../src/gi_simulator/skills/qiqi/mechanics.py) |
| `character:qiqi.c2`<br>冰寒蚀骨 | before_hit | 二命，七七的普通攻击或重击命中受冰元素或冻结影响的敌人 | 造成的伤害提升 15%（命中时判定） | [before_hit](../../src/gi_simulator/skills/qiqi/mechanics.py) |

# character:lyney 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:lyney.prop_arrow`<br>隐具魔术箭与隐具余数 | build_effects / sample_cast | 二段蓄力发射隐具魔术箭时，当前生命值高于 60% | 消耗 20% 生命值上限（最低降至 60%），获得 1 层「隐具余数」（上限 5 层），并在命中时召唤怪笑猫猫帽 | [drain_for_prop_arrow](../../src/gi_simulator/skills/lyney/mechanics.py) |
| `character:lyney.grin_malkin_hat`<br>怪笑猫猫帽与礼花术弹 | followup / battle_adapter | 隐具魔术箭或爆发礼花召唤；到期、被顶替或被战技引爆时 | 按创建时快照面板发射礼花术弹造成火元素重击伤害（战技引爆改为钝击与独立附着冷却） | [battle_adapter](../../src/gi_simulator/skills/lyney/battle.py) |
| `character:lyney.spiritbreath_thorn`<br>始基力：芒性 · 灵息之刺 | battle_adapter | 隐具魔术箭命中后，每 6 秒至多一次 | 42 帧后降下灵息之刺造成 0U 火元素重击伤害 | [battle_adapter](../../src/gi_simulator/skills/lyney/battle.py) |
| `character:lyney.skill`<br>眩惑光戏法 | build_effects / battle_adapter | 施放元素战技（非怪笑帽帽猫状态） | 清除全部「隐具余数」，每层提高战技倍率并恢复 20% 生命值上限；引爆场上全部怪笑猫猫帽 | [build_effects](../../src/gi_simulator/skills/lyney/mechanics.py) |
| `character:lyney.burst`<br>大魔术·灵迹巡游 | build_effects / battle_adapter | 施放元素爆发，持续 3 秒（可提前施放战技解除） | 化形为怪笑帽帽猫对身边敌人造成至多一次火伤；结束时引爆礼花造成火元素爆发伤害、召唤 1 顶帽子并获得 1 层隐具余数 | [build_effects](../../src/gi_simulator/skills/lyney/mechanics.py) |
| `character:lyney.a1`<br>惊险演出（突破一） | before_hit / after_hit | 隐具魔术箭消耗了生命值时召唤的怪笑猫猫帽命中敌人 | 该顶帽子造成的礼花术弹倍率提高 80% 攻击力，并在命中时恢复 3 点元素能量（每顶一次） | [after_hit](../../src/gi_simulator/skills/lyney/mechanics.py) |
| `character:lyney.a4`<br>完场喝彩（突破二） | before_hit | 林尼对处于火元素影响下的敌人造成伤害 | 伤害提升 60%，队伍中每名其他火元素角色额外提升 20%，上限 100%（命中时实时判定） | [before_hit](../../src/gi_simulator/skills/lyney/mechanics.py) |
| `character:lyney.c1`<br>空取奇思的手艺（一命） | battle_adapter / mechanics | 解锁一命；隐具魔术箭命中（15 秒冷却） | 怪笑猫猫帽上限提升至 2 顶；隐具魔术箭额外召唤 1 顶帽子并额外获得 1 层隐具余数 | [summon_hat](../../src/gi_simulator/skills/lyney/mechanics.py) |
| `character:lyney.c2`<br>巧言贴耳的诱引（二命） | collect_buffs / battle_adapter | 解锁二命且林尼在场上，每 2 秒叠 1 层（至多 3 层），退场清除 | 每层「集意专注」提高 20% 暴击伤害 | [collect_buffs](../../src/gi_simulator/skills/lyney/mechanics.py) |
| `character:lyney.c4`<br>熟稔习练的筹谋（四命） | after_hit | 解锁四命，火元素重击命中敌人后 | 目标火元素抗性降低 20%，持续 6 秒 | [after_hit](../../src/gi_simulator/skills/lyney/mechanics.py) |
| `character:lyney.c6`<br>违心的笑（六命） | build_effects / battle_adapter | 解锁六命，发射隐具魔术箭时 | 额外发射一枚礼花术弹·重奏，造成礼花术弹 80% 的火元素重击伤害 | [before_hit](../../src/gi_simulator/skills/lyney/mechanics.py) |

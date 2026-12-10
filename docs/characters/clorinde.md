# character:clorinde 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:clorinde.vigil`<br>夜巡 | action / battle | 施放狩夜之巡 | 进入夜巡 7.5 秒（退场解除）：普攻转为驰猎，战技转为贯夜（不受战技冷却限制），无法重击；贯夜以外的治疗转为 80%（突破四 100%）治疗量的生命之契 | [build_effects](../../src/gi_simulator/skills/clorinde/mechanics.py) |
| `character:clorinde.swift_hunt`<br>驰猎 | action / after_hit | 夜巡中普通攻击 | 生命之契不低于 100% 时为普通射击，否则为穿透射击并赋予 35% 生命值上限的生命之契；命中时降下流涌之刃（10 秒一次） | [after_hit](../../src/gi_simulator/skills/clorinde/mechanics.py) |
| `character:clorinde.impale`<br>贯夜 | action | 夜巡中施放元素战技 | 按施放时的生命之契：0% 普通突进；低于 100% 按生命之契的一定比例治疗并提高伤害；不低于 100% 为贯夜·契令（三段，按更高比例治疗） | [impale](../../src/gi_simulator/skills/clorinde/mechanics.py) |
| `character:clorinde.burst`<br>残光将终 | action | 施放元素爆发 | 按生命值上限赋予生命之契（第 13 帧），造成五段雷元素伤害 | [build_effects](../../src/gi_simulator/skills/clorinde/mechanics.py) |
| `character:clorinde.a1`<br>破夜的明焰 | on_event / before_hit | 突破一，队伍触发雷元素相关反应（每层独立 15 秒，至多 3 层） | 克洛琳德的雷元素普攻与残光将终的伤害提高攻击力的 20%×层数，至多 1800 | [apply_hit_modifiers](../../src/gi_simulator/skills/clorinde/mechanics.py) |
| `character:clorinde.a4`<br>契令的酬偿 | health / buffs | 突破四，生命之契不低于 100% 时数值变化（每层独立 15 秒，至多 2 层） | 暴击率 +10%/层；夜巡中治疗转化比例提升至 100% | [on_health_events](../../src/gi_simulator/skills/clorinde/mechanics.py) |
| `character:clorinde.c1`<br>「自此，行过烛影之帷」 | after_hit | 一命，夜巡中雷元素普攻命中（1.2 秒一次） | 夜巡之影两次协同攻击，各造成 30% 攻击力的雷元素普攻伤害 | [after_hit](../../src/gi_simulator/skills/clorinde/mechanics.py) |
| `character:clorinde.c2`<br>「自此，直面长夜之危」 | before_hit | 二命 | 破夜的明焰改为攻击力的 30%×层数，至多 2700 | [apply_hit_modifiers](../../src/gi_simulator/skills/clorinde/mechanics.py) |
| `character:clorinde.c4`<br>「铭记泪，生命与仁爱」 | before_hit | 四命，残光将终命中 | 每 1% 生命之契提高 2% 伤害，至多 200%（命中时读取） | [apply_hit_modifiers](../../src/gi_simulator/skills/clorinde/mechanics.py) |
| `character:clorinde.c6`<br>「为此，勿将希望弃扬」 | action / buffs | 六命 | 施放狩夜之巡后 12 秒暴击率 +10%、暴击伤害 +70%；贯夜·契令时唤出明烛之影（200% 攻击力，1 秒一次，每次夜巡至多 6 次）；受击时的明烛之影与减伤不模拟 | [collect_buffs](../../src/gi_simulator/skills/clorinde/mechanics.py) |
| `character:clorinde.expire`<br>克洛琳德状态到期 | expiry | 夜巡、破夜的明焰 / 契令的酬偿各层、流涌之刃 / 一命 / 六命间隔结束 | 清除对应状态 | [expire_clorinde](../../src/gi_simulator/skills/clorinde/mechanics.py) |
| `character:clorinde.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/clorinde/definition.py) |

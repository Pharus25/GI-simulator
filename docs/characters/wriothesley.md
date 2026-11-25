# character:wriothesley 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:wriothesley.chilling`<br>寒烈的惩裁 | action / before_hit / after_hit | 施放冰牙突驰后 10 秒内（退场解除） | 生命值高于 50% 时斥逐拳倍率乘以战技倍率；强化斥逐拳命中时损失 4.5% 生命值上限（0.1 秒一次） | [apply_hit_modifiers](../../src/gi_simulator/skills/wriothesley/mechanics.py) |
| `character:wriothesley.rebuke`<br>惩戒·凌跃拳 | action / after_hit | 突破一，生命值低于 60% 时施放重击（5 秒一次） | 重击强化为惩戒·凌跃拳：伤害提升 50%，命中后恢复 30% 生命值上限 | [rebuke_ready](../../src/gi_simulator/skills/wriothesley/mechanics.py) |
| `character:wriothesley.a4`<br>检偿之敕 | health / buffs | 突破四，寒烈的惩裁期间场上的莱欧斯利生命值因有效治疗提升或降低（任意来源） | 获得一层检偿之敕（至多 5 层），每层攻击力 +6%；再次施放战技时清零 | [on_health_events](../../src/gi_simulator/skills/wriothesley/mechanics.py) |
| `character:wriothesley.burst`<br>黑金狼噬 | action | 施放元素爆发 | 五段冰锥伤害，之后流涌之刃造成一次不附着的冰元素伤害（10 秒一次） | [build_effects](../../src/gi_simulator/skills/wriothesley/mechanics.py) |
| `character:wriothesley.c1`<br>予行恶者以惩惧 | after_hit | 一命 | 恩典之诫改为：生命值低于 60% 或寒烈的惩裁期间第五段斥逐拳命中时获得（2.5 秒一次）；惩戒·凌跃拳伤害提升改为 200%，命中时延长寒烈的惩裁 4 秒（每次一次） | [after_hit](../../src/gi_simulator/skills/wriothesley/mechanics.py) |
| `character:wriothesley.c2`<br>予骄暴者以镣锁 | action / before_hit | 二命，寒烈的惩裁期间施放黑金狼噬 | 每层检偿之敕使本次爆发伤害提升 40%（施放时锁定） | [apply_hit_modifiers](../../src/gi_simulator/skills/wriothesley/mechanics.py) |
| `character:wriothesley.c4`<br>予贞苦者以拯赎 | health / battle | 四命 | 惩戒·凌跃拳的治疗提升为 50%；莱欧斯利受到溢出治疗时，在场则自身攻击速度 +20%（4 秒），后台则全队攻击速度 +10%（6 秒），后者替换前者 | [on_health_events](../../src/gi_simulator/skills/wriothesley/mechanics.py) |
| `character:wriothesley.c6`<br>予无罪者以念抚 | action / before_hit | 六命，惩戒·凌跃拳 | 暴击率 +10%、暴击伤害 +80%，并额外造成一次相同的重击伤害（冰锥） | [apply_hit_modifiers](../../src/gi_simulator/skills/wriothesley/mechanics.py) |
| `character:wriothesley.expire`<br>莱欧斯利状态到期 | expiry | 寒烈的惩裁、检偿之敕、扣血 / 恩典之诫间隔或四命攻速结束 | 清除对应状态 | [expire_wriothesley](../../src/gi_simulator/skills/wriothesley/mechanics.py) |
| `character:wriothesley.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或受队伍天赋加成 | 普攻在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/wriothesley/definition.py) |

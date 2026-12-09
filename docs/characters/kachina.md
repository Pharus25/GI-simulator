# character:kachina 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:kachina.skill`<br>出击，冲天转转！ | action / battle adapter | 点按召唤独立冲天转转，长按召唤并搭乘；冲天转转存在时再按战技切换搭乘/脱离（不再进入冷却） | 获得 60 点夜魂值并进入夜魂加持；独立冲天转转每 2 秒冲击地面，搭乘时普攻改为冲击地面，每次消耗 10 点夜魂值，耗尽时结束加持并消失 | [build_effects](../../src/gi_simulator/skills/kachina/mechanics.py) |
| `character:kachina.burst`<br>现在，认真时间！ | action | 施放元素爆发 | 基于防御力造成岩元素范围伤害，并展开持续 12 秒的超级钻钻领域 | [build_effects](../../src/gi_simulator/skills/kachina/mechanics.py) |
| `character:kachina.a1`<br>山的回声 | on_event / buffs | 突破一，队伍触发「夜魂迸发」后 12 秒内 | 卡齐娜获得 20% 岩元素伤害加成 | [on_nightsoul_burst](../../src/gi_simulator/skills/kachina/mechanics.py) |
| `character:kachina.a4`<br>坚岩之重 | before_hit | 突破四，冲天转转（搭乘或独立）造成伤害时 | 基础伤害提高卡齐娜当前防御力的 20% | [apply_hit_modifiers](../../src/gi_simulator/skills/kachina/mechanics.py) |
| `character:kachina.c1`<br>晶片，也是一种宝石 | battle cast / on_event | 一命，搭乘或脱离冲天转转时；队伍角色获取结晶晶片或触发月结晶反应时（每 5 秒至多一次） | 拾取附近结晶晶片；为卡齐娜恢复 3 点元素能量 | [on_crystallize_event](../../src/gi_simulator/skills/kachina/mechanics.py) |
| `character:kachina.c2`<br>不能少了…冲天转转 | action | 二命，施放元素爆发时 | 恢复 20 点夜魂值；若场上没有冲天转转，则进入夜魂加持并召唤独立冲天转转 | [build_effects](../../src/gi_simulator/skills/kachina/mechanics.py) |
| `character:kachina.c4`<br>敌人越多，越要小心 | buffs | 四命，超级钻钻领域存在期间（单目标模型按 1 名敌人计算） | 当前场上角色防御力提升 8% | [collect_buffs](../../src/gi_simulator/skills/kachina/mechanics.py) |
| `character:kachina.c6`<br>这一次，我一定要赢 | on_event / battle adapter | 六命，当前场上角色的护盾被替换或摧毁时（每 5 秒至多一次） | 造成相当于卡齐娜防御力 200% 的岩元素范围伤害（1U 独立附着） | [on_shield_end](../../src/gi_simulator/skills/kachina/mechanics.py) |
| `character:kachina.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成 | 战技在 3 命提升 3 级；爆发在 5 命提升 3 级；总等级封顶 15，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/kachina/definition.py) |

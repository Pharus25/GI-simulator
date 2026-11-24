# character:alhaitham 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:alhaitham.mirror`<br>琢光镜 | action | 施放共相·理式摹写（点按或长按） | 产生 1 枚琢光镜，未持有时额外 1 枚；至多 3 枚 | [gain_mirrors](../../src/gi_simulator/skills/alhaitham/mechanics.py) |
| `character:alhaitham.infusion`<br>琢光镜·草元素转化 | before_hit | 持有琢光镜时，艾尔海森的普通攻击、重击与下落攻击 | 转为无法被附魔覆盖的草元素伤害 | [infuse](../../src/gi_simulator/skills/alhaitham/mechanics.py) |
| `character:alhaitham.projection`<br>光幕攻击 | battle | 艾尔海森在场、持有琢光镜，普通攻击、重击或下落攻击命中敌人（1.6 秒一次） | 按琢光镜数量造成 1～3 次草元素伤害（攻击力 + 元素精通）；命中产 1 个草元素微粒（1.5 秒一次） | [battle_adapter](../../src/gi_simulator/skills/alhaitham/battle.py) |
| `character:alhaitham.mirror_decay`<br>琢光镜·消失 | expiry | 琢光镜持有期间每 4 秒；艾尔海森退场 | 琢光镜逐枚消失；退场时全部消失 | [expire_in_place](../../src/gi_simulator/skills/alhaitham/mechanics.py) |
| `character:alhaitham.burst`<br>殊境·显象缚结 | action | 施放元素爆发 | 消耗全部琢光镜，造成 4 + 2 × 消耗数次草元素伤害；2 秒后若在场，产生 3 − 消耗数枚 | [build_effects](../../src/gi_simulator/skills/alhaitham/mechanics.py) |
| `character:alhaitham.a1`<br>四因订顽 | battle | 突破一，按帧战斗中重击或下落攻击命中敌人（12 秒一次） | 产生 1 枚琢光镜（先于本次光幕攻击判定） | [battle_adapter](../../src/gi_simulator/skills/alhaitham/battle.py) |
| `character:alhaitham.a4`<br>谜林道破 | before_hit | 突破四，光幕攻击与殊境·显象缚结造成伤害 | 每点元素精通使伤害提升 0.1%，至多 100%（命中时读取） | [apply_hit_modifiers](../../src/gi_simulator/skills/alhaitham/mechanics.py) |
| `character:alhaitham.c1`<br>直观 | battle | 一命，按帧战斗中光幕攻击命中敌人（1 秒一次） | 共相·理式摹写冷却时间减少 1.2 秒 | [battle_adapter](../../src/gi_simulator/skills/alhaitham/battle.py) |
| `character:alhaitham.c2`<br>辩章 | action | 二命，每产生 1 枚琢光镜（数量已达上限也触发） | 元素精通提升 50 点，持续 8 秒，至多 4 层，独立计时 | [gain_mirrors](../../src/gi_simulator/skills/alhaitham/mechanics.py) |
| `character:alhaitham.c4`<br>义贯 | action | 四命，施放殊境·显象缚结 | 每消耗 1 枚使其他角色元素精通提升 30 点；每产生 1 枚使艾尔海森获得 10% 草元素伤害加成；持续 15 秒 | [build_effects](../../src/gi_simulator/skills/alhaitham/mechanics.py) |
| `character:alhaitham.c6`<br>正理 | action / buffs | 六命：爆发后固定产生 3 枚；产生琢光镜时数量已达上限 | 暴击率提升 10%、暴击伤害提升 70%，持续 6 秒；持续期间再次触发则剩余时间增加 6 秒 | [gain_mirrors](../../src/gi_simulator/skills/alhaitham/mechanics.py) |
| `character:alhaitham.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/alhaitham/definition.py) |

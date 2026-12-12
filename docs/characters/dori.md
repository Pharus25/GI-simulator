# character:dori 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:dori.skill_after_sales`<br>镇灵之灯·烦恼解决炮 · 售后服务弹 | action | 断除烦恼炮命中敌人后（1 命额外增加 1 枚） | 于命中后第 46、59 帧（1 命再加第 59 帧）命中售后服务弹，命中当帧快照，与断除烦恼炮共用战技附着冷却 | [battle_adapter](../../src/gi_simulator/skills/dori/battle.py) |
| `character:dori.burst_jinni`<br>卡萨扎莱宫的无微不至 · 灯中幽精 | periodic | 施放元素爆发，第 11 帧召唤灯中幽精（场上同时至多存在一个） | 第 11 帧起每 2 秒共 6 次为当前场上角色恢复生命值（实时生命上限、施放时快照治疗加成）与固定元素能量（不受充能影响）；第 28 帧起每 24 帧共 32 次造成连接雷伤（施放时快照，180 帧独立附着冷却）并使场上角色每角色 180 帧限频附着雷元素 | [battle_adapter](../../src/gi_simulator/skills/dori/battle.py) |
| `character:dori.a1`<br>披沙沥金 | on_event | 突破等级 ≥ 1，灯中幽精存在期间，当前场上角色触发感电、月感电、超导、星超导、超载、原激化、超激化、超绽放、雷扩散或雷结晶 | 战技冷却时间缩短 1 秒，每 3 秒至多触发一次 | [battle_adapter](../../src/gi_simulator/skills/dori/battle.py) |
| `character:dori.a4`<br>利上加利 | after_hit | 突破等级 ≥ 4，每次施放战技的断除烦恼炮或售后服务弹首次命中敌人 | 按该攻击快照的元素充能效率每 100% 恢复 5 点元素能量，至多 15 点 | [battle_adapter](../../src/gi_simulator/skills/dori/battle.py) |
| `character:dori.c1`<br>追加投资 | action | 命之座 ≥ 1 命 | 断除烦恼炮命中后产生的售后服务弹增加 1 枚（共 3 枚） | [build_effects](../../src/gi_simulator/skills/dori/mechanics.py) |
| `character:dori.c2`<br>特许经营 | periodic | 命之座 ≥ 2 命，灯中幽精治疗相连角色时 | 从该角色处发射镇灵炮，造成 50% 攻击力雷元素伤害（出手时快照，10 帧后命中，独立附着冷却，无天赋伤害类型） | [battle_adapter](../../src/gi_simulator/skills/dori/battle.py) |
| `character:dori.c4`<br>酌盈剂虚 | periodic | 命之座 ≥ 4 命，每次连接伤害判定时检查当前场上角色 | 生命值低于 50% 时受治疗加成 +50%，能量低于 50% 时元素充能效率 +30%，持续 48 帧并在每跳刷新 | [battle_adapter](../../src/gi_simulator/skills/dori/battle.py) |
| `character:dori.c6`<br>漫掷万镒 | action | 命之座 ≥ 6 命，施放战技后 3 秒内 | 获得雷元素附魔；普攻开始与命中时附魔均有效且多莉在场时，命中为全队恢复多莉生命值上限 4% 的生命值，每 0.1 秒至多一次 | [combat_hooks](../../src/gi_simulator/skills/dori/hooks.py) |

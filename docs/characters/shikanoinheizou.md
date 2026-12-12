# character:shikanoinheizou 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:shikanoinheizou.normal_attacks`<br>不动流格斗术 | action | 施放普通攻击、重击或下落攻击 | 造成五段七击风元素普攻、风元素重击或下落伤害；普攻共用标准附着冷却，重击与坠地冲击独立附着 | [build_effects](../../src/gi_simulator/skills/shikanoinheizou/mechanics.py) |
| `character:shikanoinheizou.skill_declension`<br>勠心拳 · 变格与正论 | before_hit | 施放点按或长按战技，消耗当前变格层数（至多 4 层） | 长按蓄力每 45 帧叠加 1 层变格；每层提升勠心拳倍率，4 层正论额外大幅提升倍率，命中后清零 | [apply_skill_declension](../../src/gi_simulator/skills/shikanoinheizou/mechanics.py) |
| `character:shikanoinheizou.skill_particles`<br>勠心拳产球 | after_hit | 勠心拳命中敌人（0.2 秒冷却） | 0/1 层产 2 个、2/3 层 50% 几率产 2 或 3 个、4 层产 3 个风元素微粒 | [battle_adapter](../../src/gi_simulator/skills/shikanoinheizou/battle.py) |
| `character:shikanoinheizou.burst_iris`<br>聚风蹴 · 聚风真眼 | after_hit | 不动流·真空弹命中后（扩散消耗之后，gcsim 同）敌人仍处于火、水、雷或冰元素附着 | 施加对应元素的聚风真眼，40 帧后爆发造成对应元素范围伤害（单目标至多 1 次） | [resolve_hit_triggers](../../src/gi_simulator/skills/shikanoinheizou/mechanics.py) |
| `character:shikanoinheizou.a1`<br>反论稽古 | on_event | 突破 1 以上，鹿野院平藏在场上触发扩散或星扩散反应（0.1 秒冷却） | 获得 1 层勠心拳的「变格」效果 | [apply_swirl_a1](../../src/gi_simulator/skills/shikanoinheizou/mechanics.py) |
| `character:shikanoinheizou.a4`<br>因由勘破 | after_hit | 突破 4 以上，勠心拳命中敌人 | 队伍中除鹿野院平藏外所有角色元素精通提升 80 点，持续 10 秒 | [resolve_hit_triggers](../../src/gi_simulator/skills/shikanoinheizou/mechanics.py) |
| `character:shikanoinheizou.c1`<br>称名少年事件簿 | on_switch | 1 命以上，鹿野院平藏登场（10 秒冷却） | 5 秒内普通攻击速度提升 15%，并获得 1 层「变格」效果 | [battle_adapter](../../src/gi_simulator/skills/shikanoinheizou/battle.py) |
| `character:shikanoinheizou.c2`<br>殊解诸因探案集 | action | 2 命以上施放聚风蹴 | 提升缉拿风穴牵引效果并延长至 1 秒（单目标下不模拟牵引与范围） | [build_effects](../../src/gi_simulator/skills/shikanoinheizou/mechanics.py) |
| `character:shikanoinheizou.c3`<br>暗文隐语谜题册 | talent_level | 3 命以上 | 勠心拳技能等级提高 3 级 | [build_effects](../../src/gi_simulator/skills/shikanoinheizou/mechanics.py) |
| `character:shikanoinheizou.c4`<br>虚言假说百物语 | after_hit | 4 命以上，聚风真眼爆发命中 | 首次爆发恢复 9 点元素能量，后续每次额外恢复 1.5 点，单次爆发至多恢复 13.5 点 | [resolve_hit_triggers](../../src/gi_simulator/skills/shikanoinheizou/mechanics.py) |
| `character:shikanoinheizou.c5`<br>禁室密所大图鉴 | talent_level | 5 命以上 | 聚风蹴技能等级提高 3 级 | [build_effects](../../src/gi_simulator/skills/shikanoinheizou/mechanics.py) |
| `character:shikanoinheizou.c6`<br>奇想天开捕物帐 | before_hit | 6 命以上施放勠心拳 | 每层「变格」使本次勠心拳暴击率提升 4%；拥有「正论」时暴击伤害提升 32% | [apply_skill_declension](../../src/gi_simulator/skills/shikanoinheizou/mechanics.py) |

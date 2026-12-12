# character:kaveh 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:kaveh.rupture`<br>画则巧施 / 繁绘隅穹 · 草原核迸发 | action | 战技命中 3 帧后、爆发命中时、六命天园之光命中时 | 场上的草原核立即迸发（丰穰之核、诳言之核不受影响） | [battle_adapter](../../src/gi_simulator/skills/kaveh/battle.py) |
| `character:kaveh.burst_infusion`<br>繁绘隅穹 · 草元素附魔 | before_hit | 繁绘隅穹持续期间，卡维在场 | 普攻、重击、下落攻击转为无法被附魔覆盖的草元素伤害 | [before_hit](../../src/gi_simulator/skills/kaveh/mechanics.py) |
| `character:kaveh.burst_core_bonus`<br>繁绘隅穹 · 草原核增伤 | prepare_reaction_damage | 繁绘隅穹持续期间，队伍中角色触发的草原核（含丰穰之核）迸发 | 迸发伤害提升（按爆发等级） | [prepare_reaction_damage](../../src/gi_simulator/skills/kaveh/mechanics.py) |
| `character:kaveh.a1`<br>营造者的担当 | on_reaction_damage | 突破等级 ≥ 1，卡维在场时草原核迸发或烈绽放（单目标模型中超绽放的小范围伤害打不到角色，gcsim 默认站位同） | 恢复卡维元素精通 300% 的生命值，每 0.5 秒至多一次；草原核对角色的伤害本身不结算 | [on_reaction_damage](../../src/gi_simulator/skills/kaveh/mechanics.py) |
| `character:kaveh.a4`<br>工艺家的奇想 | after_hit | 突破等级 ≥ 4，繁绘隅穹持续期间普攻、重击或下落攻击命中 | 元素精通 +25，至多 4 层，每 0.1 秒至多一次；随繁绘隅穹结束移除 | [add_mastery_stack](../../src/gi_simulator/skills/kaveh/mechanics.py) |
| `character:kaveh.c1`<br>高门的谒礼 | action | 命之座 ≥ 1，施放战技 | 3 秒内卡维受治疗加成 +25%（草元素抗性提升不影响伤害，未模拟） | [c1_effect](../../src/gi_simulator/skills/kaveh/mechanics.py) |
| `character:kaveh.c2`<br>御驿的径迹 | action | 命之座 ≥ 2，繁绘隅穹持续期间 | 普通攻击攻速 +15% | [battle_adapter](../../src/gi_simulator/skills/kaveh/battle.py) |
| `character:kaveh.c4`<br>百柱的酣宴 | prepare_reaction_damage | 命之座 ≥ 4，卡维触发的草原核迸发 | 迸发伤害提升 60% | [prepare_reaction_damage](../../src/gi_simulator/skills/kaveh/mechanics.py) |
| `character:kaveh.c6`<br>天园的理想 | resolved | 命之座 ≥ 6，繁绘隅穹持续期间普攻、重击或下落攻击命中 | 18 帧后造成攻击力 61.8% 的草元素伤害并令草原核迸发，每 3 秒至多一次 | [battle_adapter](../../src/gi_simulator/skills/kaveh/battle.py) |

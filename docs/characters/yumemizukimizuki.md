# character:yumemizukimizuki 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:yumemizukimizuki.skill`<br>秋沙歌枕巡礼 | action / battle adapter | 施放元素战技（第 0 帧锁面板，进入持续 5 秒的梦浮状态；退场或再次施放元素战技时结束） | 造成 1U 风元素范围伤害；梦浮期间每 44 帧发射持续攻击（飞行 30 帧，按施放时面板造成 1U 风元素战技伤害，1.2 秒附着冷却组）；战技伤害命中每 0.5 秒产 1 个风元素微粒，每次施放至多 4 个；梦浮期间不能普攻、重击、下落攻击与跳跃，再次施放元素战技只结束梦浮 | [build_effects](../../src/gi_simulator/skills/yumemizukimizuki/mechanics.py) |
| `character:yumemizukimizuki.swirl_bonus`<br>梦浮·扩散增伤 | prepare_reaction_damage | 梦浮状态下，队伍中任意角色触发扩散或星扩散造成伤害 | 扩散伤害提升「战技等级比例 × 梦见月瑞希元素精通 / 100」，星扩散按星扩散比例提升；伤害时读取实时元素精通 | [prepare_reaction_damage](../../src/gi_simulator/skills/yumemizukimizuki/mechanics.py) |
| `character:yumemizukimizuki.burst`<br>安乐秘汤疗法 | action / periodic | 施放元素爆发（第 93 帧命中，之后每 1.5 秒生成 1 枚梦见风名物点心，共 8 枚） | 造成 2U 风元素爆发伤害；点心在生成 18 帧后被当前场上角色拾取：生命值高于 70% 时爆炸造成 1U 梦念冲击波伤害（生成时锁面板），否则按元素精通治疗拾取者（梦见月瑞希自己拾取时治疗量 +100%）；burst[pickup=0] 时 4 秒后自行爆炸 | [snack_effects](../../src/gi_simulator/skills/yumemizukimizuki/mechanics.py) |
| `character:yumemizukimizuki.a1`<br>名月浮声 | on_event | 突破一，梦见月瑞希在梦浮状态下触发扩散或星扩散（每 0.3 秒至多一次，每次梦浮至多两次） | 梦浮持续时间延长 2.5 秒 | [on_event](../../src/gi_simulator/skills/yumemizukimizuki/mechanics.py) |
| `character:yumemizukimizuki.a4`<br>昼想夜梦 | on_party_damage / on_reaction_damage | 突破四，梦浮状态下其他队员的火/水/冰/雷元素攻击（含其触发的剧变反应伤害）命中敌人（每 0.3 秒至多一次，按 gcsim） | 梦见月瑞希元素精通 +100，持续 4 秒 | [trigger_a4](../../src/gi_simulator/skills/yumemizukimizuki/mechanics.py) |
| `character:yumemizukimizuki.c1`<br>宿雾若水遥 | battle adapter / prepare_reaction_damage | 一命，梦浮状态下每 3.5 秒对敌人施加 3 秒的二十三夜待（记录施加时的元素精通）；敌人受到扩散或星扩散（风元素部分）伤害时移除 | 此次扩散伤害提升元素精通的 1100%，星扩散提升 550%（附加基础伤害） | [prepare_reaction_damage](../../src/gi_simulator/skills/yumemizukimizuki/mechanics.py) |
| `character:yumemizukimizuki.c2`<br>缠忆君影梦相见 | buffs | 二命，进入梦浮状态时（按本地描述取进入时的元素精通） | 梦浮期间其他队员火、水、冰、雷元素伤害加成提升「元素精通 × 0.04%」 | [collect_buffs](../../src/gi_simulator/skills/yumemizukimizuki/mechanics.py) |
| `character:yumemizukimizuki.c4`<br>泉轻流花暖 | action | 四命，拾取梦见风名物点心 | 同时造成伤害与治疗，并为梦见月瑞希恢复 5 点元素能量（每次元素爆发至多 4 次） | [snack_effects](../../src/gi_simulator/skills/yumemizukimizuki/mechanics.py) |
| `character:yumemizukimizuki.c6`<br>慕念萦心间 | prepare_reaction_damage | 六命，梦浮状态下队伍中角色触发扩散或星扩散 | 扩散伤害可以暴击（暴击率固定 30%、暴击伤害固定 100%）；星扩散暴击率 +10%、暴击伤害 +20% | [prepare_reaction_damage](../../src/gi_simulator/skills/yumemizukimizuki/mechanics.py) |
| `character:yumemizukimizuki.expire`<br>梦见月瑞希状态到期 | expiry | 梦浮、二十三夜待或突破一/突破四间隔到期 | 清除或复位对应状态 | [expire](../../src/gi_simulator/skills/yumemizukimizuki/mechanics.py) |
| `character:yumemizukimizuki.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或战技受队伍天赋加成 | 战技在 3 命提升三级；爆发在 5 命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/yumemizukimizuki/definition.py) |

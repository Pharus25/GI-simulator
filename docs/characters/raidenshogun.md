# character:raidenshogun 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:raidenshogun.eye`<br>雷罚恶曜之眼 | action / buffs | 施放元素战技 | 全队获得 25 秒雷罚恶曜之眼：元素爆发伤害按各自元素能量上限提升 | [collect_buffs](../../src/gi_simulator/skills/raidenshogun/mechanics.py) |
| `character:raidenshogun.eye_strike`<br>雷罚恶曜之眼·协同攻击 | after_hit | 获授恶曜之眼的角色的攻击命中（协同攻击自身除外），队伍每 0.9 秒一次 | 造成雷元素战技伤害；反应伤害（直接与剧变）不触发 | [after_hit](../../src/gi_simulator/skills/raidenshogun/mechanics.py) |
| `character:raidenshogun.resolve`<br>诸愿百眼之轮 | prepare_action | 其他队伍角色施放元素爆发 | 按其元素能量上限积攒愿力（一命雷元素 ×1.8、其他 ×1.2），至多 60 层 | [prepare_action](../../src/gi_simulator/skills/raidenshogun/mechanics.py) |
| `character:raidenshogun.burst`<br>奥义·梦想真说 | action / before_hit | 施放元素爆发 | 梦想一刀，消耗全部愿力提高伤害；进入梦想一心（离场时结束） | [build_effects](../../src/gi_simulator/skills/raidenshogun/mechanics.py) |
| `character:raidenshogun.isshin`<br>梦想一心 | action / before_hit / after_hit | 梦想一心期间的普攻、重击与下落 | 雷元素爆发伤害，按消耗的愿力提高；命中为全队恢复能量（1 秒一次，至多 5 次） | [after_hit](../../src/gi_simulator/skills/raidenshogun/mechanics.py) |
| `character:raidenshogun.a1`<br>万千的愿望 | battle | 突破一，队伍获得元素微粒或晶球，3 秒一次 | 积攒 2 层愿力 | [gain_resolve](../../src/gi_simulator/skills/raidenshogun/mechanics.py) |
| `character:raidenshogun.a4`<br>殊胜之御体 | buffs / after_hit | 突破四，元素充能效率超过 100% 的部分每 1% | 雷元素伤害加成 +0.4%，梦想一心回能 +0.6% | [collect_buffs](../../src/gi_simulator/skills/raidenshogun/mechanics.py) |
| `character:raidenshogun.c2`<br>斩铁断金 | buffs | 二命，梦想一刀与梦想一心期间雷电将军的攻击 | 无视敌人 60% 防御力 | [collect_buffs](../../src/gi_simulator/skills/raidenshogun/mechanics.py) |
| `character:raidenshogun.c4`<br>誓奉常道 | expiry | 四命，梦想一心结束（含离场） | 其他队伍角色攻击力提升 30%，持续 10 秒 | [end_isshin](../../src/gi_simulator/skills/raidenshogun/mechanics.py) |
| `character:raidenshogun.c6`<br>负愿前行 | after_hit | 六命，梦想一心期间元素爆发伤害命中，1 秒一次、至多 5 次 | 其他队伍角色元素爆发冷却缩短 1 秒 | [after_hit](../../src/gi_simulator/skills/raidenshogun/mechanics.py) |
| `character:raidenshogun.expire`<br>雷电将军状态到期 | expiry | 恶曜之眼、梦想一心或限频结束 | 清除对应状态 | [expire_raiden](../../src/gi_simulator/skills/raidenshogun/mechanics.py) |
| `character:raidenshogun.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/raidenshogun/definition.py) |

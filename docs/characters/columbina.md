# character:columbina 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:columbina.lunar_enable`<br>月兆祝赐·借汝月光 | reaction_capabilities | 哥伦比娅在队伍中 | 感电 / 绽放 / 水元素结晶转为月感电 / 月绽放 / 月结晶；哥伦比娅计为月兆角色，队伍月兆提升一级 | [reaction_capabilities](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.lunar_base`<br>月曜反应基础伤害提升 | prepare_reaction_damage | 队伍角色造成月曜反应伤害 | 基于哥伦比娅生命值上限，每 1000 点提升 0.2% 基础伤害，至多 7% | [prepare_reaction_damage](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.ripple`<br>引力涟漪 | action / periodic | 施放元素战技（涟漪已存在时只刷新持续时间） | 持续二十五秒，每 117 帧造成按生命值上限计算的水元素伤害 | [build_effects](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.gravity`<br>引力值 | on_event / on_reaction_damage | 引力涟漪存在期间，队伍触发月曜反应或造成月曜反应伤害 | 两秒内每秒积攒 10 点引力值（二命 +34%），记入最近一次月曜反应的类型；达到 60 点触发引力干涉 | [gain_gravity](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.interference`<br>引力干涉 | action | 引力值达到上限（一命：施放战技时立即触发，15 秒一次） | 按积攒最多的类型造成直接月感电、5 段直接月绽放或直接月结晶伤害（按生命值上限计算） | [interference](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.moondew`<br>月露涤荡 | action | 拥有草露时进行重击 | 消耗一枚草露，造成三段按生命值上限计算的直接月绽放伤害 | [build_effects](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.domain`<br>月之领域 | action / prepare_reaction_damage | 施放元素爆发后 20 秒内（单目标：角色始终位于领域中） | 月曜反应伤害提升 | [prepare_reaction_damage](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.a1`<br>月亮诱发的疯狂 | action / buffs | 突破一，触发引力干涉 | 哥伦比娅暴击率提升 5%，持续 10 秒，至多 3 层 | [collect_buffs](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.a4_extra`<br>新月自己的法则·额外攻击 | reaction_extra_hit | 突破四，月之领域存在（单目标：角色始终位于领域中） | 雷暴云雷击、月笼谐奏的每次攻击有 33% 概率额外进行一次 | [reaction_extra_hit](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.a4_dew`<br>新月自己的法则·山月草露 | battle | 突破四，月之领域中触发月绽放反应 | 为队伍提供一枚山月草露，每 18 秒至多 3 枚 | [on_event](../../src/gi_simulator/skills/columbina/battle.py) |
| `character:columbina.c1`<br>遍照花海，隐入群山 | action | 一命：施放战技时立即触发一次引力干涉（15 秒一次）；满辉时按类型提供额外效果 | 月感电：当前场上角色恢复 6 点能量；月结晶：雨海护盾（只保护哥伦比娅自身）；月绽放：抗打断（不模拟） | [interference](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.c2`<br>为夜增辉，与君遥伴 | action / buffs | 二命，触发引力干涉 | 引力值积攒速度提升 34%；生命值上限提升 40%，持续 8 秒；满辉时当前场上角色按类型获得攻击力 / 元素精通 / 防御力 | [collect_buffs](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.c4`<br>花岚云翳，山岩树影 | action / before_hit | 四命，触发引力干涉，15 秒一次 | 恢复 4 点能量，本次引力干涉伤害提升（生命值上限 12.5% / 2.5% / 12.5%） | [interference](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.c6`<br>夜昏且暗，且随月光 | on_event / buffs | 六命，月之领域中触发月曜反应 | 八秒内全队对应元素伤害的暴击伤害提升 80% | [on_event](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.elevation`<br>命座擢升 | prepare_reaction_damage | 一至六命 | 全队月曜反应伤害擢升，累计 1.5% / 8.5% / 10% / 11.5% / 13% / 20% | [prepare_reaction_damage](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.expire`<br>哥伦比娅状态到期 | expiry | 引力涟漪、月之领域、月诱、皎辉、六命或限频结束 | 清除对应状态 | [expire_columbina](../../src/gi_simulator/skills/columbina/mechanics.py) |
| `character:columbina.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/columbina/definition.py) |

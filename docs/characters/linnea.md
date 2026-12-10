# character:linnea 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:linnea.lunar_enable`<br>月兆祝赐·栖地考察 | reaction_capabilities | 莉奈娅在队伍中 | 队伍的水元素结晶转为月结晶；莉奈娅计为月兆角色，队伍月兆提升一级 | [reaction_capabilities](../../src/gi_simulator/skills/linnea/mechanics.py) |
| `character:linnea.lunar_base`<br>月结晶基础伤害提升 | prepare_reaction_damage | 队伍角色造成月结晶伤害（含直接月结晶） | 基于莉奈娅防御力，每 100 点提升 0.7% 基础伤害，至多 14% | [prepare_reaction_damage](../../src/gi_simulator/skills/linnea/mechanics.py) |
| `character:linnea.lumi`<br>对策·露米呀吼吼！ | action / battle adapter | 点按战技以超厉害形态召唤露米（持续 25 秒）；战技动作结束后 30 帧内连续点按 skill_feed 投喂 | 超厉害形态周期造成 2 段捶捶乱打，三次一轮，有月笼时第三次换成加力重锤（直接月结晶）；加力重锤与百万吨重锤不附着元素；skill_feed 连续点按期间露米停止攻击且不消耗持续时间，百万吨重锤（直接月结晶）按点按完成时锁定的面板结算，命中后转为普通厉害形态；其余攻击按命中时实时属性结算 | [build_effects](../../src/gi_simulator/skills/linnea/mechanics.py) |
| `character:linnea.burst`<br>备忘·绝境生存指南 | action | 施放元素爆发 | 首次治疗全队并持续 12 秒治疗当前场上角色（按防御力）；露米不在场时以超厉害形态召唤，在场时仅重置持续时间 | [build_effects](../../src/gi_simulator/skills/linnea/mechanics.py) |
| `character:linnea.a1`<br>野外观察手记 | action / applied_effects | 突破一，露米在场上 | 敌人岩元素抗性降低 15%；月兆·满辉时再降低 15%；露米离场即失效 | [apply_lumi_shred](../../src/gi_simulator/skills/linnea/mechanics.py) |
| `character:linnea.a4`<br>万类博物图鉴 | buffs | 突破四 | 当前场上角色为月兆角色时提升其元素精通，否则提升莉奈娅自己的元素精通，提升值为莉奈娅防御力的 5% | [collect_buffs](../../src/gi_simulator/skills/linnea/mechanics.py) |
| `character:linnea.c1`<br>未完成的分类 | action / on_reaction_state / prepare_reaction_damage | 一命，施放战技或触发月笼谐奏获得 6 层历览编录（持续 10 秒，至多 18 层） | 月结晶伤害消耗 1 层增加防御力×75% 基础伤害；百万吨重锤消耗至多 5 层，每层增加防御力×150% | [prepare_reaction_damage](../../src/gi_simulator/skills/linnea/mechanics.py) |
| `character:linnea.c2`<br>喜或悲的谕告 | on_reaction_state / buffs / prepare_reaction_damage / battle resolved | 二命，触发月笼谐奏后 8 秒内；月兆·满辉时加力重锤或百万吨重锤命中 | 队伍水/岩角色暴击伤害 +40%，百万吨重锤暴击伤害再 +150%；满辉时加力重锤与百万吨重锤命中触发一次月笼谐奏 | [reaction_state](../../src/gi_simulator/skills/linnea/mechanics.py) |
| `character:linnea.c4`<br>专家的直感觉 | on_reaction_state / buffs | 四命，触发月笼谐奏后 5 秒内 | 莉奈娅与当前场上角色防御力各提升 25%（莉奈娅在场上时叠加至 50%） | [collect_buffs](../../src/gi_simulator/skills/linnea/mechanics.py) |
| `character:linnea.c6`<br>黄金猎犬之梦 | action / on_reaction_state / prepare_reaction_damage | 六命；月兆·满辉 | 一命获得时直接叠满 18 层，消耗 2 倍层数且加成为原本的 150%；满辉时队伍月结晶伤害擢升 25% | [prepare_reaction_damage](../../src/gi_simulator/skills/linnea/mechanics.py) |
| `character:linnea.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在 3 命提升 3 级；爆发在 5 命提升 3 级；总等级封顶 15，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/linnea/definition.py) |

# character:yoimiya 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:yoimiya.skill`<br>焰硝庭火舞 | action / before_hit / battle adapter | 施放元素战技进入庭火焰硝状态（持续 10 秒，按帧战斗 611 帧，退场解除） | 将宵宫普通攻击转为火元素炽焰箭并按战技倍率系数提高伤害（1U、标准附着冷却），期间普通攻击命中每 2 秒产 1 个火元素微粒，二段蓄力无法产生焰硝矢 | [before_hit](../../src/gi_simulator/skills/yoimiya/mechanics.py) |
| `character:yoimiya.aimed`<br>烟火打扬·焰硝矢 | action / battle adapter | 重击瞄准射击（hold=0 物理瞄准；hold=1 满蓄力火箭；hold=2～4 附加 1～3 枚焰硝矢，庭火焰硝期间不产生焰硝矢） | 满蓄力火箭造成 1U 火元素重击伤害（无附着冷却）；焰硝矢各自造成 1U 火元素重击伤害（标准附着冷却） | [build_effects](../../src/gi_simulator/skills/yoimiya/mechanics.py) |
| `character:yoimiya.burst`<br>琉金云间草 | action / after_hit / on_party_damage / battle adapter | 施放元素爆发命中敌人，为敌人附上琉金火光（持续 10 秒，一命 14 秒） | 第 0 帧锁面板、第 75 帧造成 2U 火元素范围爆发伤害（钝击，与琉金火光共用标准附着冷却）；除宵宫外队友的普通攻击、重击、下落攻击、元素战技或元素爆发命中受琉金火光影响的敌人时，每 2 秒引发一次 1U 火元素爆发爆炸伤害（触发帧锁面板、1 帧后命中、钝击）；击败敌人转移与倒下解除不模拟 | [on_party_damage](../../src/gi_simulator/skills/yoimiya/mechanics.py) |
| `character:yoimiya.a1`<br>袖火百景图 | after_hit / buffs | 突破一，庭火焰硝持续期间宵宫在场上以普通攻击（含六命额外炽焰箭）命中敌人 | 每层为宵宫提供 2% 火元素伤害加成，持续 3 秒，至多叠加 10 层（20%），再次命中刷新持续时间 | [after_hit](../../src/gi_simulator/skills/yoimiya/mechanics.py) |
| `character:yoimiya.a4`<br>炎昼风物诗 | action / battle adapter | 突破四，施放琉金云间草（按帧战斗于第 75 帧生效） | 队伍中所有其他角色（不含宵宫自己）攻击力提高 10%，并根据当前袖火百景图层数每层额外提高 1%（至多 20%），持续 15 秒 | [a4_effects](../../src/gi_simulator/skills/yoimiya/mechanics.py) |
| `character:yoimiya.c1`<br>赤玉琉金 | after_hit | 一命，施放琉金云间草附上琉金火光 | 琉金火光持续时间延长 4 秒（10 秒 → 14 秒）；单目标模型下敌人不会被击败，击败敌人提高攻击力 20% 效果不模拟 | [after_hit](../../src/gi_simulator/skills/yoimiya/mechanics.py) |
| `character:yoimiya.c2`<br>万灯送火 | after_hit | 二命，宵宫造成的火元素伤害暴击（前台与后台均可触发） | 宵宫获得 25% 火元素伤害加成，持续 6 秒 | [after_hit](../../src/gi_simulator/skills/yoimiya/mechanics.py) |
| `character:yoimiya.c4`<br>花火职人心得 | on_party_damage / battle adapter | 四命，宵宫自己的琉金火光引发爆炸 | 焰硝庭火舞冷却时间减少 1.2 秒（72 帧） | [on_party_damage](../../src/gi_simulator/skills/yoimiya/mechanics.py) |
| `character:yoimiya.c6`<br>长野原龙势流星群 | action / battle adapter | 六命，庭火焰硝持续期间宵宫主动进行普通攻击（按帧战斗 50% 几率，显式接口由 YoimiyaInputs.c6_extra_arrow 确认） | 额外发射一枚炽焰箭，造成原本普通攻击（含庭火焰硝倍率，一段/四段计两击之和）60% 的火元素普通攻击伤害（第 0 帧锁面板、首击放箭帧 + travel + 5 帧命中，与普攻共用标准附着冷却，不产球，可叠袖火百景图与触发二命） | [build_effects](../../src/gi_simulator/skills/yoimiya/mechanics.py) |
| `character:yoimiya.expire`<br>宵宫状态到期 | expiry | 庭火焰硝、袖火百景图、琉金火光或琉金火光爆炸间隔到期 | 清除或复位对应状态 | [expire](../../src/gi_simulator/skills/yoimiya/mechanics.py) |
| `character:yoimiya.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成 | 战技在 3 命提升三级；爆发在 5 命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/yoimiya/definition.py) |

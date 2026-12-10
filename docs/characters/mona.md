# character:mona 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:mona.skill`<br>水中幻愿 | action | 点按或长按施放元素战技（冷却 12 秒，支持 skill_hold 或 skill[hold=1]） | 施放时锁面板，造成 4 段水元素持续伤害与 1 段水元素爆裂伤害；爆裂命中产 3 个水微粒（33% 几率 4 个） | [build_effects](../../src/gi_simulator/skills/mona/mechanics.py) |
| `character:mona.torrent`<br>虚实流动 | action / battle | 冲刺自动改为替代冲刺虚实流动（支持 dash[f=N] 延长移动帧数） | 现身时造成 0 伤害 1U 水附着；持续移动触发突破一虚影与六命重击叠层 | [build_effects](../../src/gi_simulator/skills/mona/mechanics.py) |
| `character:mona.burst`<br>星命定轨 | action / after_hit | 施放元素爆发（冷却 15 秒，消耗 60 能量） | 施加持续 8 秒的泡影与 1U 水附着；非冻结敌人受击或 8 秒到期时泡影破裂，1 帧后造成 2U 水爆发伤害并开启星异 | [build_effects](../../src/gi_simulator/skills/mona/mechanics.py) |
| `character:mona.omen`<br>星异 | buffs | 敌人处于泡影或星异状态期间（命中时实时读取，不随锁面板冻结） | 全队攻击该敌人时获得按爆发天赋等级计的伤害加成（42%～60%） | [collect_buffs](../../src/gi_simulator/skills/mona/mechanics.py) |
| `character:mona.a1`<br>「老太婆来抓我啊！」 | battle / action | 突破一，进入虚实流动持续满 2 秒（每 120 帧） | 自动凝聚持续 2 秒的虚影，破裂造成 50% 水中幻愿爆裂倍率的水元素战技伤害（1U 水，不产球） | [battle_adapter](../../src/gi_simulator/skills/mona/battle.py) |
| `character:mona.a4`<br>「托付于命运吧！」 | buffs | 突破四，常驻 | 莫娜的水元素伤害加成提升，提升量相当于元素充能效率的 20% | [collect_buffs](../../src/gi_simulator/skills/mona/mechanics.py) |
| `character:mona.c1`<br>沉没的预言 | after_hit / battle | 一命，队伍成员攻击命中处于星异状态下的敌人（按帧战斗 1 帧后生效，持续 8 秒） | 攻击者的蒸发、感电、月感电、水元素扩散与月结晶反应伤害提升 15%（冻结延长游戏与 gcsim 均未生效） | [after_hit](../../src/gi_simulator/skills/mona/mechanics.py) |
| `character:mona.c2`<br>星月的连珠 | battle | 二命，莫娜的普通攻击命中敌人（5 秒冷却） | 20% 几率在 53 帧后自动施放一次重击 | [battle_adapter](../../src/gi_simulator/skills/mona/battle.py) |
| `character:mona.c4`<br>灭绝的预言 | buffs | 四命，敌人处于泡影或星异状态期间（命中时实时读取） | 队伍中所有角色暴击率提升 15% | [collect_buffs](../../src/gi_simulator/skills/mona/mechanics.py) |
| `character:mona.c6`<br>厄运的修辞 | buffs / after_hit / battle | 六命，虚实流动移动期间第 59 帧起每 60 帧叠 1 层（至多 3 层，刷新 8 秒） | 每层使莫娜下一次重击伤害提升 60%（至多 180%），重击命中后清零 | [collect_buffs](../../src/gi_simulator/skills/mona/mechanics.py) |
| `character:mona.expire`<br>莫娜状态到期 | expiry | 泡影、星异或六命层数到期 | 清除对应状态（按帧战斗中泡影到期自动破裂并开启星异） | [expire_mona](../../src/gi_simulator/skills/mona/mechanics.py) |
| `character:mona.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或天赋受队伍等级加成 | 爆发在 3 命提升三级；战技在 5 命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/mona/definition.py) |

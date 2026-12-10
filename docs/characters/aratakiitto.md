# character:aratakiitto 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:aratakiitto.normal_stacks`<br>喧哗屋传说 · 乱神之怪力 | after_hit / battle adapter | 普通攻击第二段、第四段命中敌人，或怒目鬼王期间第一段、第三段命中敌人；施放战技或冲刺后不重置普攻连击段数 | 第二段提供 1 层、第四段提供 2 层，怒目鬼王期间第一段与第三段各提供 1 层乱神之怪力（至多 5 层，持续 60 秒并刷新） | [after_hit](../../src/gi_simulator/skills/aratakiitto/mechanics.py) |
| `character:aratakiitto.charged_attack`<br>喧哗屋传说 · 荒泷逆袈裟 / 左一文字斩 | action / battle adapter | 施放重击；拥有乱神之怪力时施展荒泷逆袈裟，否则施展左一文字斩 | 每次荒泷逆袈裟消耗 1 层乱神之怪力（消耗最后一层时打出荒泷逆袈裟终结伤害，其余打出连斩伤害）；按帧战斗在第 0 帧锁面板并按上一动作减去前摇 | [build_effects](../../src/gi_simulator/skills/aratakiitto/mechanics.py) |
| `character:aratakiitto.skill`<br>魔杀绝技·赤牛发破！ | action / after_hit / battle adapter | 施放元素战技（点按或长按；支持 skill[travel,ushihit] 参数） | 第 14 帧锁定面板并进入 10 秒冷却，默认第 18 帧造成 1U 岩元素战技伤害（钝击），命中时提供 1 层乱神之怪力并产 3～4 个岩元素微粒；召唤持续 6 秒的阿丑，离开时（到期或被新阿丑顶替）再提供 1 层乱神之怪力；嘲讽与受击耐久度不模拟（ushihit 参数可按 2 秒间隔模拟受击产层） | [build_effects](../../src/gi_simulator/skills/aratakiitto/mechanics.py) |
| `character:aratakiitto.burst`<br>最恶鬼王·一斗轰临！！ | action / buffs / battle adapter | 施放元素爆发（70 能量、18 秒冷却；支持 burst[prestack=1] 模拟 N1 接爆发预叠层） | 进入怒目鬼王状态（上游 11 秒，按帧战斗 795 帧，退场解除）：普攻、重击、下落攻击转为无法被附魔覆盖的岩元素伤害，普通攻击攻速提高 10%（gcsim 只在普通攻击状态中生效：爆发、战技后的首段普攻不加速，接在普攻之后的第一刀逆袈裟加速），按施放瞬间防御力锁定攻击力加成（10 级 103.68% / 13 级 122.4%），普攻第一、三段命中各提供 1 层乱神之怪力；自身全抗性降低 20% 不模拟 | [build_effects](../../src/gi_simulator/skills/aratakiitto/mechanics.py) |
| `character:aratakiitto.a1`<br>荒泷第一 | action / battle adapter | 突破一，连续施展荒泷逆袈裟 | 每次逆袈裟连斩使接下来的斩击攻速提高 10%，至多 30%，连续施展结束时清除（gcsim 只在重击状态中生效，逆袈裟之后的第一段普攻也加速）；抗打断提升不模拟 | [battle_adapter](../../src/gi_simulator/skills/aratakiitto/battle.py) |
| `character:aratakiitto.a4`<br>赤鬼之血 | before_hit | 突破四，荒泷逆袈裟（连斩与终结一击，不含左一文字斩）命中时 | 伤害提高等同于荒泷一斗防御力 35% 的附加基础伤害（按帧战斗读取重击第 0 帧锁定的防御力） | [before_hit](../../src/gi_simulator/skills/aratakiitto/mechanics.py) |
| `character:aratakiitto.c1`<br>倘若不知，我讲你听 | action / battle adapter | 一命，施放最恶鬼王·一斗轰临！！后 | 获得 2 层乱神之怪力，1 秒后每 0.5 秒再获得 1 层，共 3 次（按帧战斗于爆发后第 75、135、165、195 帧结算） | [battle_adapter](../../src/gi_simulator/skills/aratakiitto/battle.py) |
| `character:aratakiitto.c2`<br>纠集众人，斗倒御岳 | action / battle adapter | 二命，施放最恶鬼王·一斗轰临！！后按队伍中岩元素角色数（含自身，至多 3 名） | 每名岩角色使元素爆发冷却减少 1.5 秒、为荒泷一斗恢复 6 点元素能量（至多减 4.5 秒、回 18 能量；按帧战斗于第 9 帧结算） | [battle_adapter](../../src/gi_simulator/skills/aratakiitto/battle.py) |
| `character:aratakiitto.c4`<br>奉行牢狱，茶饭之所 | state / battle adapter | 四命，怒目鬼王状态结束时（自然到期或退场，每次爆发至多触发一次） | 队伍中所有角色防御力提升 20%、攻击力提升 20%，持续 10 秒 | [c4_effects](../../src/gi_simulator/skills/aratakiitto/mechanics.py) |
| `character:aratakiitto.c6`<br>在下荒泷一斗是也 | buffs / action / battle adapter | 六命，重击常驻暴击伤害提高；施展荒泷逆袈裟时 50% 几率触发不消耗层数 | 重击暴击伤害提高 70%；施展荒泷逆袈裟时有 50% 几率不消耗乱神之怪力（仅剩 1 层且触发时仍打出连斩而非终结一击；显式接口通过 AratakiittoInputs.c6_preserve_stack 控制） | [collect_buffs](../../src/gi_simulator/skills/aratakiitto/mechanics.py) |

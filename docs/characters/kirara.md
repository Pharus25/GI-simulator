# character:kirara 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:kirara.skill_shield`<br>安全运输护盾 | action / battle | 施放呜喵町飞足（点按或长按） | 展开吸收量为生命值上限百分比+固定值的草元素护盾，持续 12 秒；已存在同来源护盾时剩余吸收量叠加（不超过吸收量上限）并刷新持续时间 | [skill_shield_event](../../src/gi_simulator/skills/kirara/mechanics.py) |
| `character:kirara.parcel`<br>猫箱急件 | action / battle | 长按呜喵町飞足（hold / short_hold） | 进入猫箱急件状态，每 0.5 秒造成一次冲撞伤害，结束时施放翻正爪击并按持续时间计算 8～12 秒冷却 | [battle_adapter](../../src/gi_simulator/skills/kirara/battle.py) |
| `character:kirara.a1`<br>加固包装 | battle | 突破一以上，猫箱急件期间冲撞触及敌人（每 0.5 秒至多 1 层，上限 3 层） | 猫箱急件结束时每层生成 20% 安全运输护盾吸收量的护盾，并与现有护盾叠加、刷新 12 秒 | [a1_shield_event](../../src/gi_simulator/skills/kirara/mechanics.py) |
| `character:kirara.a4`<br>应时惑目之灵 | before_hit | 突破四以上，造成元素战技或元素爆发伤害 | 按命中时生命值上限，每 1000 点提升 0.4% 战技伤害、0.3% 爆发伤害 | [apply_a4_bonus](../../src/gi_simulator/skills/kirara/mechanics.py) |
| `character:kirara.cardamom`<br>猫草豆蔻 | action / battle | 施放秘法·惊喜特派，一命每 8000 点生命值上限额外生成 1 枚（至多 4 枚） | 分裂 6～10 枚猫草豆蔻（第 34 帧锁面板），hits 枚在 mine_delay 帧爆炸，其余在 12 秒存在时间结束后逐枚爆炸 | [battle_adapter](../../src/gi_simulator/skills/kirara/battle.py) |
| `character:kirara.c2`<br>安全运输护盾·要件 | action | 二命以上，猫箱急件冲撞触及队伍中其他角色（单人按帧模式无联机队友，仅通过显式输入触发） | 为目标队友施加安全运输护盾·要件，吸收量为护盾上限的 40%，持续 12 秒（每 10 秒对每位角色至多 1 次） | [c2_shield_events](../../src/gi_simulator/skills/kirara/mechanics.py) |
| `character:kirara.c4`<br>猫草小豆蔻 | battle | 四命以上，受安全运输护盾或要件保护的当前场上角色普攻/重击/下落命中敌人（每 3.8 秒至多 1 次） | 协同施放猫草小豆蔻造成 200% 攻击力草元素爆发伤害 | [battle_adapter](../../src/gi_simulator/skills/kirara/battle.py) |
| `character:kirara.c6`<br>沿途百景会心 | action / battle | 六命以上，施放元素战技或元素爆发 | 15 秒内队伍中所有角色获得 12% 全元素伤害加成 | [c6_effects](../../src/gi_simulator/skills/kirara/mechanics.py) |

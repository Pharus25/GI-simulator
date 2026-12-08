# character:chongyun 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:chongyun.skill`<br>灵刃·重华叠霜 · 重华叠霜领域 | action | 施放元素战技「灵刃·重华叠霜」 | 造成 2U 冰元素战技伤害（第 0 帧锁面板，第 36 帧命中并产 4 颗冰微粒），并在第 36 帧展开持续 10 秒的重华叠霜领域。 | [cast_skill](../../src/gi_simulator/skills/chongyun/mechanics.py) |
| `character:chongyun.infusion`<br>灵刃·重华叠霜 · 冰元素附魔 | before_hit | 单手剑、双手剑或长柄武器角色处于重华叠霜领域及残留时间内，进行物理普通攻击、重击或下落攻击 | 将物理伤害转化为冰元素伤害（优先级低于不可覆盖自身附魔与班尼特六命火附魔，高于刻晴雷附魔）。 | [before_hit](../../src/gi_simulator/skills/chongyun/mechanics.py) |
| `character:chongyun.a1`<br>突破一 · 吐纳真定 | battle | 突破等级至少为 1，单手剑、双手剑或长柄武器角色处于重华叠霜领域及残留时间内 | 普通攻击的攻击速度提升 8%（常驻效果，首段普攻即生效）。 | [battle_adapter](../../src/gi_simulator/skills/chongyun/battle.py) |
| `character:chongyun.a4`<br>突破四 · 追冰剑诀 | after_hit | 突破等级至少为 4，重华叠霜领域自然消失或因重放战技提前替换 | 唤出灵刃造成 100% 战技倍率的 1U 冰元素战技伤害（锁定战技第 0 帧面板），命中使敌人冰元素抗性降低 10%，持续 8 秒。 | [after_hit](../../src/gi_simulator/skills/chongyun/mechanics.py) |
| `character:chongyun.burst`<br>灵刃·云开星落 · 灵刃降落 | action | 施放元素爆发「灵刃·云开星落」 | 依次召唤 3 柄（六命 4 柄）巨大灵刃，每柄造成独立附着的 1U 冰元素爆发伤害（实时读取面板）。 | [cast_burst](../../src/gi_simulator/skills/chongyun/mechanics.py) |
| `character:chongyun.c1`<br>一命 · 释凌咏冰 | action | 命之座至少为 1，施放普通攻击第四段 | 向前方释放 3 道冰之刃（53 / 58 / 63 帧），每道造成 50% 攻击力的 1U 无附着冷却冰元素伤害（无伤害类型、非钝击）。 | [build_effects](../../src/gi_simulator/skills/chongyun/mechanics.py) |
| `character:chongyun.c2`<br>二命 · 周天运转 | battle | 命之座至少为 2，处于重华叠霜领域及残留时间内的任意角色施放元素战技或元素爆发 | 对应元素战技与元素爆发的冷却时间减少 15%（不限武器类型，与双风共鸣加算叠加）。 | [battle_adapter](../../src/gi_simulator/skills/chongyun/battle.py) |
| `character:chongyun.c4`<br>四命 · 浮云霜天 | after_hit | 命之座至少为 4，重云在前台攻击命中处于冰元素影响（含冻结）下的敌人，且未处于 2 秒冷却 | 重云恢复 1 点元素能量，进入 2 秒冷却。 | [after_hit](../../src/gi_simulator/skills/chongyun/mechanics.py) |
| `character:chongyun.c6`<br>六命 · 四灵捧圣 | before_hit | 命之座至少为 6，施放「灵刃·云开星落」 | 额外召唤 1 柄灵刃（共 4 柄）；敌人生命值百分比低于重云时（显式输入 enemy_lower_hp_ratio），爆发伤害提升 15%。 | [before_hit](../../src/gi_simulator/skills/chongyun/mechanics.py) |

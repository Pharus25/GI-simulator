# character:wanderer 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:wanderer.skill`<br>羽画·风姿华歌 | action / battle | 施放元素战技 | 造成 1 次风元素伤害并进入「优风倾姿」状态（最长 20 秒，空居力 100 点、每 6 帧消耗 1 点，期间不可切人）。普攻与重击转为「空居·不生断」与「空居·刀风界」（重击不耗体力，倍率分别为战技倍率乘以对应普攻/重击倍率）。点数归零（在下一个动作时）或再次施放战技时退出（结束时产生 26 帧下落延迟，再按战技后接低空下落为 7 帧），战技 6 秒冷却从退出时起算；状态内普重命中每 2 秒至多产 1 个风微粒。 | [build_effects](../../src/gi_simulator/skills/wanderer/mechanics.py) |
| `character:wanderer.burst`<br>狂言·式乐五番 | action / battle | 施放元素爆发 | 造成 5 段风元素范围伤害（第 55 帧锁面板，第 92/98/104/110/116 帧命中）。若处于优风倾姿状态，使用对应帧表并在施放时清零空居力；状态与突破一增益保留到下一个动作，下一个动作退出状态并计入 26 帧下落延迟（切人时直接退出，gcsim 同）。 | [build_effects](../../src/gi_simulator/skills/wanderer/mechanics.py) |
| `character:wanderer.a1`<br>拾玉得花 | action / buffs / after_hit | 突破一，施放羽画·风姿华歌时接触水/火/冰/雷元素（至多 2 种） | 本次优风倾姿获得对应强化（状态结束时移除）：水=空居力上限与当前点数 +20；火=攻击力 +30%；冰=暴击率 +20%；雷=普攻/重击命中恢复 0.8 点能量（每 0.2 秒至多一次）。 | [collect_buffs](../../src/gi_simulator/skills/wanderer/mechanics.py) |
| `character:wanderer.a4`<br>梦迹一风 | after_hit / action / battle | 突破四，优风倾姿下空居·不生断或空居·刀风界命中敌人（每 0.1 秒至多判定一次） | 基础 16% 概率获得「倾落」（未触发则下次 +12%）；按帧战斗使用战斗 RNG 抽样（期望模式下同样按状态路径抽样），显式模式可通过 trigger_a4 指定或使用确定性默认。持有倾落时下次空中加速不消耗空居力，并在 16/18/21/25 帧发射 4 枚风矢（飞行 30 帧，独立 1 秒附着冷却），各造成 35% 攻击力风伤。 | [after_hit](../../src/gi_simulator/skills/wanderer/mechanics.py) |
| `character:wanderer.c1`<br>初番·茂风流羽行 | battle / action | 一命，处于优风倾姿状态 | 空居·不生断与空居·刀风界攻速 +10%；解锁突破四时，风矢倍率提升至 60% 攻击力。 | [attack_speed](../../src/gi_simulator/skills/wanderer/battle.py) |
| `character:wanderer.c2`<br>二番·箙岛廓白浪 | before_hit | 二命，在优风倾姿状态下施放狂言·式乐五番 | 依据（空居力上限 − 当前空居力）每点使本次元素爆发伤害 +4%，至多 +200%。 | [apply_hit_modifiers](../../src/gi_simulator/skills/wanderer/mechanics.py) |
| `character:wanderer.c4`<br>四番·花月歌浮舟 | action | 四命（需突破一），施放羽画·风姿华歌至少触发 1 种拾玉得花效果 | 从剩余未触发元素中随机额外获得 1 种强化（至多同时持有 3 种；按帧战斗使用战斗 RNG，显式模式可通过 c4_element 指定）。 | [build_effects](../../src/gi_simulator/skills/wanderer/mechanics.py) |
| `character:wanderer.c6`<br>祝言·霞幕倾松风 | after_hit / battle | 六命，优风倾姿下主动施放的空居·不生断命中敌人 | 8 帧后额外造成原伤害 40% 的风元素普攻伤害（独立 2 秒附着冷却）；空居力低于 40 点时恢复 4 点（每 0.2 秒至多一次，每次状态至多 5 次）。 | [after_hit](../../src/gi_simulator/skills/wanderer/mechanics.py) |

# character:xiao 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:xiao.skill`<br>风轮两立 | action / battle adapter | 施放元素战技（初始 2 次充能，冷却 10 秒） | 第 0 帧锁定面板并进入 10 秒冷却，第 4 帧造成 1U 风元素战技伤害（6 帧内至多附着 1 次）；非靖妖傩舞状态下施放的战技命中时产生 3 个风元素微粒；空中施放位移不模拟 | [build_effects](../../src/gi_simulator/skills/xiao/mechanics.py) |
| `character:xiao.burst`<br>靖妖傩舞 | action / buffs / battle adapter | 施放元素爆发进入夜叉傩面（持续 15 秒，按帧战斗为 957 帧；退场立即解除） | 普通攻击、重击与下落攻击转为无法被附魔覆盖的风元素伤害并提高伤害（按爆发等级）；按帧战斗中重击与普攻共用附着冷却、跳跃可衔接低/高空下落；自第 117 帧起每 60 帧消耗当前生命值的对应比例（共 14 次） | [collect_buffs](../../src/gi_simulator/skills/xiao/mechanics.py) |
| `character:xiao.a1`<br>降魔·平妖大圣 | buffs / battle adapter | 突破一，处于靖妖傩舞状态 | 获得 5% 全伤害加成，之后每经过 3 秒（180 帧）额外提高 5%，至多 25%（5 层）；退场或爆发结束时清除 | [collect_buffs](../../src/gi_simulator/skills/xiao/mechanics.py) |
| `character:xiao.a4`<br>坏劫·国土碾尘 | after_action / buffs / battle adapter | 突破四，施放风轮两立后（按帧战斗于第 15 帧叠加） | 之后 7 秒内风轮两立造成的伤害提高 15%，至多叠加 3 层（45%），叠加时刷新持续时间；不影响触发该层的本次战技 | [collect_buffs](../../src/gi_simulator/skills/xiao/mechanics.py) |
| `character:xiao.c1`<br>坏劫·毁坏三界 | battle adapter | 一命，常驻 | 风轮两立的可使用次数增加 1 次（2 次 → 3 次） | [battle_adapter](../../src/gi_simulator/skills/xiao/battle.py) |
| `character:xiao.c2`<br>空劫·虚空华开敷变 | buffs | 二命，魈处于队伍后台时 | 魈自身的元素充能效率提高 25% | [collect_buffs](../../src/gi_simulator/skills/xiao/mechanics.py) |
| `character:xiao.c4`<br>神通·诸苦灭尽 | buffs | 四命，魈的生命值低于 50% 时 | 魈自身的防御力提高 100% | [collect_buffs](../../src/gi_simulator/skills/xiao/mechanics.py) |
| `character:xiao.c6`<br>降魔·护法夜叉 | after_hit / battle adapter | 六命，靖妖傩舞状态下低/高空下落攻击命中至少 2 个敌人（由 XiaoInputs.plunge_targets 显式声明，单目标战斗默认 1） | 风轮两立立刻获得 1 次可使用次数，并在接下来 1 秒（按帧战斗 72 帧）内施放风轮两立无视冷却与充能消耗 | [after_hit](../../src/gi_simulator/skills/xiao/mechanics.py) |

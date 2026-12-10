# character:mualani 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:mualani.blessing`<br>夜魂加持·玛拉妮 | action / battle | 施放踏鲨破浪 | 获得 60 点夜魂值进入夜魂加持；普通攻击转为鲨鲨撕咬，冲刺与跳跃转为冲浪动作；夜魂值耗尽、再次施放或退场时结束，战技进入冷却 | [enter_blessing](../../src/gi_simulator/skills/mualani/mechanics.py) |
| `character:mualani.momentum`<br>浪势充能 | battle | 夜魂加持期间处于冲浪冲刺 / 跳跃状态并接触敌人（同一敌人 0.7 秒一次） | 获得 1 层浪势充能，至多 3 层 | [gain_momentum](../../src/gi_simulator/skills/mualani/mechanics.py) |
| `character:mualani.bite`<br>鲨鲨撕咬 | action | 夜魂加持期间普通攻击（1.8 秒冷却） | 基于生命值上限的水元素普通攻击伤害，按浪势充能层数提高；3 层时为巨浪鲨鲨撕咬并清除充能 | [bite_multiplier](../../src/gi_simulator/skills/mualani/mechanics.py) |
| `character:mualani.burst`<br>爆瀑飞弹 | action | 施放元素爆发 | 基于生命值上限的水元素爆发伤害 | [burst_multiplier](../../src/gi_simulator/skills/mualani/mechanics.py) |
| `character:mualani.a1`<br>耐热型淡水豚豚 | after_hit / expiry | 突破一，巨浪鲨鲨撕咬命中（一次夜魂加持至多 2 次） | 产生豚豚球，拾取时恢复 20 点夜魂值 | [pick_puffer](../../src/gi_simulator/skills/mualani/mechanics.py) |
| `character:mualani.a4`<br>纳塔最好的向导 | on_event / action | 突破四，队伍触发夜魂迸发 | 获得 1 层逐浪心得（20 秒，至多 3 层）；施放爆瀑飞弹时清除，每层提高生命值上限 15% 的伤害 | [on_event](../../src/gi_simulator/skills/mualani/mechanics.py) |
| `character:mualani.c1`<br>悠闲的「梅兹特利」… | action | 一命，进入夜魂加持后的第一次巨浪鲨鲨撕咬（六命：每次） | 伤害提高生命值上限的 66% | [bite_multiplier](../../src/gi_simulator/skills/mualani/mechanics.py) |
| `character:mualani.c2`<br>全力以赴玛拉妮！ | action / expiry | 二命 | 进入夜魂加持时获得 2 层浪势充能；拾取豚豚球获得 1 层；第二个豚豚球后 2 秒内额外恢复 12 点夜魂值 | [pick_puffer](../../src/gi_simulator/skills/mualani/mechanics.py) |
| `character:mualani.c4`<br>鲨鲨主食是豚豚。 | expiry / buffs | 四命 | 拾取豚豚球恢复 8 点元素能量；爆瀑飞弹伤害提升 75% | [collect_buffs](../../src/gi_simulator/skills/mualani/mechanics.py) |
| `character:mualani.expire`<br>玛拉妮状态到期 | expiry | 豚豚球拾取延迟或逐浪心得结束 | 拾取豚豚球 / 清除逐浪心得 | [expire_mualani](../../src/gi_simulator/skills/mualani/mechanics.py) |
| `character:mualani.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/mualani/definition.py) |

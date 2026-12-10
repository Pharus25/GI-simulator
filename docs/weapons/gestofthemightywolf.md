# weapon:gestofthemightywolf 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:gestofthemightywolf.attack_speed`<br>不灭的骑士道·攻击速度 | battle | 按帧战斗中装备者在上一段普通攻击动画内开始下一段普通攻击（gcsim 的普通攻击状态，首段不加速） | 普通攻击速度提升 10% | [attack_speed](../../src/gi_simulator/equipment/weapons/gest_of_the_mighty_wolf/battle.py) |
| `weapon:gestofthemightywolf.stacks`<br>四风诗系 | cast | 装备者在场时普通攻击命中/施放元素战技/开始重击，分别获得 1/2/2 层，每 0.01 秒至多一次 | 每层使造成的伤害按精炼提升，持续 4 秒（刷新），至多 4 层 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/gest_of_the_mighty_wolf/mechanics.py) |
| `weapon:gestofthemightywolf.rite_crit_damage`<br>四风诗系·魔导·秘仪 | party_buffs | 队伍拥有「魔导·秘仪」效果且持有四风诗系层数 | 每层额外使装备者的暴击伤害按精炼提升 | [rite_crit_damage_buffs](../../src/gi_simulator/equipment/weapons/gest_of_the_mighty_wolf/mechanics.py) |
| `weapon:gestofthemightywolf.expiry`<br>叠层与限频结束 | expiry | 4 秒持续时间或 0.01 秒限频结束 | 清除四风诗系层数或恢复可叠层 | [expire_gest](../../src/gi_simulator/equipment/weapons/gest_of_the_mighty_wolf/mechanics.py) |

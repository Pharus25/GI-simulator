# weapon:thedaybreakchronicles 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:thedaybreakchronicles.buffs`<br>渐起的晓风 | buffs | 普攻、战技、爆发各自持有 0～6 层（初始各 6 层，战斗中每秒衰减 1 层；命中时实时读取） | 按各自当前层数提升对应类别伤害 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/the_daybreak_chronicles/mechanics.py) |
| `weapon:thedaybreakchronicles.hit`<br>渐起的晓风·命中叠层 | party_hit | 装备者的普攻、战技或爆发命中敌人前（后台亦可，每类每 0.1 秒至多一次） | 加层并刷新衰减计时：普通为对应类别 +1 层；魔导·秘仪时普攻/战技/爆发全类别各 +2 层，上限 6 层（本次命中即生效） | [gain_stack_on_hit](../../src/gi_simulator/equipment/weapons/the_daybreak_chronicles/mechanics.py) |
| `weapon:thedaybreakchronicles.expiry`<br>渐起的晓风·衰减与间隔 | expiry | 每秒衰减或 0.1 秒同类命中间隔结束 | 对应类别层数减 1 或恢复同类命中叠层资格 | [expire_the_daybreak_chronicles](../../src/gi_simulator/equipment/weapons/the_daybreak_chronicles/mechanics.py) |

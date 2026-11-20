# weapon:wolffang 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:wolffang.damage`<br>战技与爆发增伤 | hit | 装备者的元素战技或元素爆发伤害 | 伤害按精炼提升 | [hit_buffs](../../src/gi_simulator/equipment/weapons/wolf_fang/mechanics.py) |
| `weapon:wolffang.stacks`<br>暴击率叠层 | hit | 装备者在场时元素战技或元素爆发命中敌人（各自每 0.1 秒一次） | 对应类型的暴击率每层提升，十秒（刷新），至多四层 | [gain_stack](../../src/gi_simulator/equipment/weapons/wolf_fang/mechanics.py) |
| `weapon:wolffang.expiry`<br>叠层结束 | expiry | 十秒或叠层间隔结束 | 清除层数或恢复可叠层 | [expire_wolf_fang](../../src/gi_simulator/equipment/weapons/wolf_fang/mechanics.py) |

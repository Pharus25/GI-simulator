# weapon:staffofthescarletsands 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:staffofthescarletsands.em_to_atk`<br>蜃气尽头的热梦·常驻转化 | buffs | 常驻 | 基于装备者元素精通按精炼比例获得攻击力加成 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/staff_of_the_scarlet_sands/mechanics.py) |
| `weapon:staffofthescarletsands.stacks`<br>赤沙之梦 | hit | 装备者在场时元素战技命中敌人（每 0.3 秒最多计 3 次） | 产生持续 10 秒的赤沙之梦，每层基于元素精通额外获得攻击力加成，至多 3 层并刷新持续时间 | [gain_stack](../../src/gi_simulator/equipment/weapons/staff_of_the_scarlet_sands/mechanics.py) |
| `weapon:staffofthescarletsands.expiry`<br>赤沙之梦结束 | expiry | 10 秒持续时间或 0.3 秒叠层计数窗口结束 | 清除层数或释放叠层计数 | [expire_staff_of_the_scarlet_sands](../../src/gi_simulator/equipment/weapons/staff_of_the_scarlet_sands/mechanics.py) |

# weapon:primordialjadewingedspear 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:primordialjadewingedspear.stacks`<br>昭理的鸢之枪 | hit | 装备者在场时自己的攻击命中敌人（每 0.3 秒至多一次） | 攻击力每层按精炼提升，至多 7 层，共用 6 秒持续时间并刷新；满层时伤害提升 | [gain_stack](../../src/gi_simulator/equipment/weapons/primordial_jade_winged_spear/mechanics.py) |
| `weapon:primordialjadewingedspear.expiry`<br>叠层结束 | expiry | 6 秒持续时间或 0.3 秒叠层间隔结束 | 清除层数或恢复可叠层 | [expire_primordial_jade_winged_spear](../../src/gi_simulator/equipment/weapons/primordial_jade_winged_spear/mechanics.py) |

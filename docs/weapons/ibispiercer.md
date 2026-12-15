# weapon:ibispiercer 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:ibispiercer.stacks`<br>秘智之眸的青睐 | on_hit / collect | 装备者在前台以重击（不含反应伤害）命中敌人，且不在 0.5 秒（30 帧）触发间隔中 | 获得 1 层增益（至多 2 层），每层提升元素精通 40/50/60/70/80 点，刷新持续时间 6 秒（360 帧） | [on_charged_hit](../../src/gi_simulator/equipment/weapons/ibis_piercer/mechanics.py) |
| `weapon:ibispiercer.expiry`<br>效果结束 | expiry | 6 秒内未再次触发叠层 | 清空层数 | [expire_in_place](../../src/gi_simulator/equipment/weapons/ibis_piercer/mechanics.py) |

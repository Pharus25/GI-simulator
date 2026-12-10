# weapon:engulfinglightning 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:engulfinglightning.attack`<br>攻击力换算 | collect | 装备即生效 | 攻击力提升元素充能效率超出 100% 部分的若干比例（有上限；换算，不递归） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/engulfing_lightning/mechanics.py) |
| `weapon:engulfinglightning.burst`<br>爆发后充能 | on_cast / collect | 施放元素爆发后 12 秒内 | 元素充能效率提升 | [open_window](../../src/gi_simulator/equipment/weapons/engulfing_lightning/mechanics.py) |
| `weapon:engulfinglightning.expiry`<br>效果结束 | expiry | 爆发后 12 秒结束 | 移除充能提升 | [expire_in_place](../../src/gi_simulator/equipment/weapons/engulfing_lightning/mechanics.py) |

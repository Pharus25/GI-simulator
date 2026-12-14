# weapon:amenomakageuchi 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:amenomakageuchi.seeds`<br>岩藏之胤·叠种 | on_cast | 装备者在场施放元素战技（不含后续或周期动作），5 秒至多触发 1 次 | 获得 1 个胤种，每个独立计时 30 秒，至多同时存在 3 个（满 3 个时覆盖最早到期的一个） | [cast_handler](../../src/gi_simulator/equipment/weapons/amenoma_kageuchi/mechanics.py) |
| `weapon:amenomakageuchi.refund`<br>岩藏之胤·回能 | on_cast / battle | 装备者在场施放元素爆发时持有至少 1 个胤种 | 立即清除持有的全部胤种，2 秒（120 帧）后按消耗数量恢复 6/7.5/9/10.5/12 点元素能量 | [cast_handler](../../src/gi_simulator/equipment/weapons/amenoma_kageuchi/mechanics.py) |
| `weapon:amenomakageuchi.expiry`<br>效果结束 | expiry | 胤种持续 30 秒到期，或 5 秒限频结束 | 移除对应胤种或恢复战技叠种可触发 | [expire_in_place](../../src/gi_simulator/equipment/weapons/amenoma_kageuchi/mechanics.py) |

# weapon:swordofnarzissenkreuz 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:swordofnarzissenkreuz.proc`<br>勇者之剑·能量冲击 | on_hit / battle | 装备者不具备「始基力」（has_arkhe 为 False），在前台以普通攻击、重击或下落攻击命中敌人且不在 12 秒限频内 | 命中后 6 帧造成指定比例攻击力的物理伤害（在第 6 帧快照并命中，切人后仍会发生），命中时起算 12 秒限频；荒/芒类型对伤害没有影响 | [trigger_energy_blast](../../src/gi_simulator/equipment/weapons/sword_of_narzissenkreuz/mechanics.py) |
| `weapon:swordofnarzissenkreuz.expiry`<br>限频结束 | expiry | 12 秒限频结束 | 恢复可触发状态 | [expire_in_place](../../src/gi_simulator/equipment/weapons/sword_of_narzissenkreuz/mechanics.py) |

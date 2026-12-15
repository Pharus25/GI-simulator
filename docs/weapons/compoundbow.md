# weapon:compoundbow 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:compoundbow.stacks`<br>注能之矢 | on_hit / collect / attack_speed | 装备者在前台，普通攻击或重击命中，0.3 秒一次 | 叠加一层（至多 4 层，共用 6 秒并在每次触发时刷新），每层提高 4%/5%/6%/7%/8% 攻击力与 1.2%/1.5%/1.8%/2.1%/2.4% 普通攻击速度 | [gain_stack](../../src/gi_simulator/equipment/weapons/compound_bow/mechanics.py) |
| `weapon:compoundbow.expiry`<br>效果结束 | expiry | 6 秒内未再次叠加，或 0.3 秒限频结束 | 清空层数或恢复可触发状态 | [expire_in_place](../../src/gi_simulator/equipment/weapons/compound_bow/mechanics.py) |

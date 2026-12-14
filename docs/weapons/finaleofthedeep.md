# weapon:finaleofthedeep 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:finaleofthedeep.skill_atk_and_bond`<br>最终的崇高 | on_cast / expiry | 装备者在场施放元素战技（10 秒限频，后续动作不触发） | 攻击力提升 15 秒，并赋予生命值上限 25% 的生命之契 | [on_skill_cast](../../src/gi_simulator/equipment/weapons/finale_of_the_deep/mechanics.py) |
| `weapon:finaleofthedeep.bond_clear_attack`<br>最终的崇高·生命之契清除 | on_health_events | 装备者的生命之契清除到 0（累计自上次清零以来的全部减少量） | 按累计清除值的比例提升固定攻击力（有上限），持续 15 秒 | [on_bond_change](../../src/gi_simulator/equipment/weapons/finale_of_the_deep/mechanics.py) |
| `weapon:finaleofthedeep.icd`<br>限频结束 | expiry | 10 秒限频结束 | 恢复施放元素战技触发攻击力提升与赋予生命之契的资格 | [expire_in_place](../../src/gi_simulator/equipment/weapons/finale_of_the_deep/mechanics.py) |

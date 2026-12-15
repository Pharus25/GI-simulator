# weapon:covenantoffrostandsnow 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:covenantoffrostandsnow.skill_em`<br>法度的制衡 | on_cast / collect | 装备者在场施放元素战技时 | 12 秒内元素精通提升 120/150/180/210/240 点，再次施放刷新持续时间 | [on_skill_cast](../../src/gi_simulator/equipment/weapons/covenant_of_frost_and_snow/mechanics.py) |
| `weapon:covenantoffrostandsnow.expiry`<br>法度的制衡结束 | expiry | 12 秒持续时间结束 | 移除元素精通加成 | [expire_in_place](../../src/gi_simulator/equipment/weapons/covenant_of_frost_and_snow/mechanics.py) |

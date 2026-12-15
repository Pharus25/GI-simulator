# weapon:sacrificialjade 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:sacrificialjade.jade`<br>碧玉流转 | collect / battle | 装备者连续处于后台 5 秒（300 帧；开局不在场从第 0 帧起算） | 获得生命值上限 32%/40%/48%/56%/64% 与元素精通 40/50/60/70/80（普通属性增益，非 Extra） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/sacrificial_jade/mechanics.py) |
| `weapon:sacrificialjade.expiry`<br>碧玉流转·失效 | expiry | 装备者登场并连续留在场上 10 秒（600 帧） | 失去生命值上限与元素精通增益 | [expire_sacrificial_jade](../../src/gi_simulator/equipment/weapons/sacrificial_jade/mechanics.py) |

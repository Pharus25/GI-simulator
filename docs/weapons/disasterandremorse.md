# weapon:disasterandremorse 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:disasterandremorse.trigger`<br>祸咎一击 | cast | 装备者在场施放元素战技（每 18 秒至多一次） | 获得 17 秒「纷争之途」及各 3 秒的「无赦」（普攻/重击增伤）与「无愈」（战技/爆发增伤）；魔导·秘仪时提升 75% | [trigger_on_skill](../../src/gi_simulator/equipment/weapons/disaster_and_remorse/mechanics.py) |
| `weapon:disasterandremorse.extend`<br>纷争延继 | hit | 「纷争之途」期间，普攻/重击命中延长「无愈」1 秒，战技/爆发命中延长「无赦」1 秒（各自每 0.1 秒至多一次） | 延长对应效果持续时间 1 秒 | [extend_on_hit](../../src/gi_simulator/equipment/weapons/disaster_and_remorse/mechanics.py) |
| `weapon:disasterandremorse.leave`<br>退场解除 | transition | 装备者退场或「纷争之途」结束 | 解除「无赦」与「无愈」效果 | [clear_on_transition](../../src/gi_simulator/equipment/weapons/disaster_and_remorse/mechanics.py) |
| `weapon:disasterandremorse.expiry`<br>效果结束 | expiry | 持续时间或冷却/延长间隔结束 | 清除对应状态或恢复触发资格 | [expire_disaster_and_remorse](../../src/gi_simulator/equipment/weapons/disaster_and_remorse/mechanics.py) |

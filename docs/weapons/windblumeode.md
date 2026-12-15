# weapon:windblumeode 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:windblumeode.skill_atk`<br>风花之愿 | on_cast / collect | 装备者在前台施放元素战技 | 6 秒内攻击力提升 16%/20%/24%/28%/32%，再次施放刷新持续时间 | [on_skill_cast](../../src/gi_simulator/equipment/weapons/windblume_ode/mechanics.py) |
| `weapon:windblumeode.expiry`<br>效果结束 | expiry | 6 秒持续时间结束 | 移除攻击力提升 | [expire_in_place](../../src/gi_simulator/equipment/weapons/windblume_ode/mechanics.py) |

# weapon:symphonistofscents 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:symphonistofscents.passive_attack`<br>常驻攻击力 | collect | 始终生效；处于后台时追加攻击力 | 按精炼提供攻击力加成 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/symphonist_of_scents/mechanics.py) |
| `weapon:symphonistofscents.healing_echo`<br>治疗回响 | healing | 本次行动存在至少一个治疗结果 | 对施放者与各受治疗目标去重，分别赋予3秒攻击力提升 | [grant_healing_echo](../../src/gi_simulator/equipment/weapons/symphonist_of_scents/mechanics.py) |

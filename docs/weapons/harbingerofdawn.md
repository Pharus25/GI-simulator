# weapon:harbingerofdawn 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:harbingerofdawn.crit_rate`<br>激励 | collect | 装备者当前生命值比例高于 90%（前后台均生效；未初始化生命值时默认满血） | 暴击率提升 14%/17.5%/21%/24.5%/28% | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/harbinger_of_dawn/mechanics.py) |

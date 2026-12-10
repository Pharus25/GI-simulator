# weapon:prototypeamber 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:prototypeamber.tick`<br>施放爆发后回能与治疗 | battle / explicit | 装备者在场施放元素爆发后六秒内每两秒（按帧战斗自动安排；显式接口用 tick_effects 结算每一次） | 装备者恢复元素能量；队伍中所有角色恢复各自生命值上限一定比例的生命值（装备者治疗加成生效） | [tick_effects](../../src/gi_simulator/equipment/weapons/prototype_amber/mechanics.py) |

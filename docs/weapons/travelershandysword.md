# weapon:travelershandysword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:travelershandysword.heal`<br>旅程 | on_particles | 装备者在场时拾取元素晶球或元素微粒（每次粒子事件触发一次） | 按装备者生命值上限的 1%/1.25%/1.5%/1.75%/2% 回复装备者自身生命值 | [on_particles](../../src/gi_simulator/equipment/weapons/travelers_handy_sword/battle.py) |

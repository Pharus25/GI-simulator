# weapon:snarehook 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:snarehook.reaction_em`<br>矫捷无影 | on_event / collect | 装备者触发元素反应（含后台、月反应与星烁反应，不含持续燃烧跳伤及超绽放、烈绽放） | 12 秒内元素精通提升 60/75/90/105/120 点（月兆·满辉时额外提升 60/75/90/105/120 点），再次触发刷新持续时间 | [on_reaction](../../src/gi_simulator/equipment/weapons/snare_hook/mechanics.py) |
| `weapon:snarehook.expiry`<br>矫捷无影结束 | expiry | 12 秒持续时间结束 | 移除元素精通加成 | [expire_in_place](../../src/gi_simulator/equipment/weapons/snare_hook/mechanics.py) |

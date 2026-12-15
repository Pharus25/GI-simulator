# weapon:missivewindspear 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:missivewindspear.reaction_boost`<br>不至之风 | on_event / collect | 装备者在场时触发任意元素反应（含草原核上的反应、超绽放/烈绽放、结晶、扩散、碎冰、月反应与星烁反应，不含持续燃烧跳伤） | 10 秒内攻击力提升 12%/15%/18%/21%/24%、元素精通提升 48/60/72/84/96 点，再次触发刷新持续时间（不叠层） | [on_reaction](../../src/gi_simulator/equipment/weapons/missive_windspear/mechanics.py) |
| `weapon:missivewindspear.expiry`<br>不至之风结束 | expiry | 10 秒持续时间结束 | 清除攻击力与元素精通加成 | [expire_in_place](../../src/gi_simulator/equipment/weapons/missive_windspear/mechanics.py) |

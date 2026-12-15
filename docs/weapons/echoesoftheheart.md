# weapon:echoesoftheheart 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:echoesoftheheart.reaction_em`<br>誓言的回音·元素精通 | event / collect_buffs | 装备者触发任意元素反应（后台可触发） | 元素精通提升，持续 12 秒，再次触发刷新持续时间 | [on_reaction](../../src/gi_simulator/equipment/weapons/echoes_of_the_heart/mechanics.py) |
| `weapon:echoesoftheheart.stellar`<br>誓言的回音·星烁反应伤害 | event / collect_buffs | 装备者触发星超导或星扩散（后台可触发） | 装备者造成的星烁反应伤害提升（含直接星烁伤害），持续 12 秒，再次触发刷新持续时间 | [on_reaction](../../src/gi_simulator/equipment/weapons/echoes_of_the_heart/mechanics.py) |
| `weapon:echoesoftheheart.expiry`<br>效果结束 | expiry | 12 秒持续时间结束 | 移除元素精通或星烁反应伤害提升效果 | [expire_echoes_of_the_heart](../../src/gi_simulator/equipment/weapons/echoes_of_the_heart/mechanics.py) |

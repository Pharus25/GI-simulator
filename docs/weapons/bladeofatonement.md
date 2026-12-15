# weapon:bladeofatonement 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:bladeofatonement.reaction_em`<br>罪责的悔赎 | on_event / collect | 装备者触发任意元素反应（含草原核上的反应与星烁反应，不含持续燃烧跳伤；后台也可触发） | 12 秒内元素精通提升 64/80/96/112/128 点，再次触发刷新持续时间 | [on_reaction](../../src/gi_simulator/equipment/weapons/blade_of_atonement/mechanics.py) |
| `weapon:bladeofatonement.stellar_atk`<br>罪责的悔赎 | on_event / collect | 装备者触发星烁反应（星超导、星扩散；不含直接星烁伤害；后台也可触发） | 12 秒内攻击力提升 16%/20%/24%/28%/32%，再次触发刷新持续时间 | [on_reaction](../../src/gi_simulator/equipment/weapons/blade_of_atonement/mechanics.py) |
| `weapon:bladeofatonement.expiry`<br>罪责的悔赎结束 | expiry | 12 秒持续时间结束 | 对应的元素精通或攻击力加成失效 | [expire_in_place](../../src/gi_simulator/equipment/weapons/blade_of_atonement/mechanics.py) |

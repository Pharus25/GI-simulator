# weapon:songofthevigil 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:songofthevigil.reaction_energy`<br>旧日和弦 | on_event | 装备者触发任意元素反应（不含持续燃烧跳伤；后台也可触发），9 秒一次 | 为装备者恢复 4/5/6/7/8 点元素能量 | [on_reaction](../../src/gi_simulator/equipment/weapons/song_of_the_vigil/mechanics.py) |
| `weapon:songofthevigil.stellar_atk`<br>旧日和弦 | on_event / collect | 装备者触发星烁反应（星超导、星扩散；不含直接星烁伤害；后台也可触发） | 12 秒内装备者攻击力提升 20%/25%/30%/35%/40%，再次触发刷新持续时间 | [on_reaction](../../src/gi_simulator/equipment/weapons/song_of_the_vigil/mechanics.py) |
| `weapon:songofthevigil.expiry`<br>效果结束 | expiry | 9 秒回能限频结束，或 12 秒攻击力加成结束 | 恢复回能可触发状态或移除攻击力加成 | [expire_in_place](../../src/gi_simulator/equipment/weapons/song_of_the_vigil/mechanics.py) |

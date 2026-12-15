# weapon:masterkey 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:masterkey.reaction`<br>迎刃而解 | on_event / party_buffs | 装备者在敌人身上触发任意元素反应（含碎冰、月反应、星烁反应；排除超绽放/烈绽放与持续燃烧跳伤；后台也可触发） | 12 秒内元素精通提升 60/75/90/105/120 点；月兆·满辉（月兆等级 ≥ 2）时额外提升 60/75/90/105/120 点，重复触发刷新 | [on_reaction](../../src/gi_simulator/equipment/weapons/master_key/mechanics.py) |
| `weapon:masterkey.expiry`<br>迎刃而解结束 | expiry | 12 秒持续时间结束 | 元素精通加成失效 | [expire_in_place](../../src/gi_simulator/equipment/weapons/master_key/mechanics.py) |

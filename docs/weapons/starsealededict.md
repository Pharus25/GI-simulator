# weapon:starsealededict 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:starsealededict.crit_damage`<br>辰星的流迹·暴击伤害 | buffs | 装备即生效 | 暴击伤害按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/star_sealed_edict/mechanics.py) |
| `weapon:starsealededict.window`<br>晶质调合 | cast | 装备者施放元素战技（前后台均可） | 20 秒内元素精通提升；再次施放时刷新持续时间并清空「炬中法度」 | [start_window](../../src/gi_simulator/equipment/weapons/star_sealed_edict/mechanics.py) |
| `weapon:starsealededict.stack`<br>炬中法度 | event | 「晶质调合」期间，队伍中任意角色触发元素反应（装备者在后台也可） | 获得一层，至多三层，每层提升元素精通；不刷新「晶质调合」 | [gain_stack](../../src/gi_simulator/equipment/weapons/star_sealed_edict/mechanics.py) |
| `weapon:starsealededict.stellar_crit_damage`<br>炬中法度·星超导暴伤 | buffs | 持有「炬中法度」 | 装备者造成的星超导反应伤害（含直接星超导）的暴击伤害按层数提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/star_sealed_edict/mechanics.py) |
| `weapon:starsealededict.expiry`<br>效果结束 | expiry | 「晶质调合」20 秒结束 | 移除「晶质调合」与全部「炬中法度」 | [expire_star_sealed_edict](../../src/gi_simulator/equipment/weapons/star_sealed_edict/mechanics.py) |

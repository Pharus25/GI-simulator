# weapon:whitelakefrostfeather 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:whitelakefrostfeather.stack`<br>湖色的哀告 | hit | 装备者的元素战技命中敌人（后台也可触发，每 0.1 秒至多一次） | 获得 1 层「湖色的哀告」（攻击力提升，持续 8 秒，至多 3 层，各层独立计时，满层替换最早一层） | [gain_stack](../../src/gi_simulator/equipment/weapons/whitelake_frostfeather/mechanics.py) |
| `weapon:whitelakefrostfeather.stellar_crit_damage`<br>雪鹄的终幕舞·星烁暴伤 | buffs | 持有 3 层「湖色的哀告」 | 装备者造成的星烁反应伤害（星超导、星扩散及直接星烁伤害）暴击伤害提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/whitelake_frostfeather/mechanics.py) |
| `weapon:whitelakefrostfeather.energy`<br>雪鹄的终幕舞·回能 | event | 持有 3 层「湖色的哀告」，且装备者触发星烁反应或造成星烁反应伤害（每 3.5 秒至多一次） | 为装备者恢复元素能量 | [refund_energy](../../src/gi_simulator/equipment/weapons/whitelake_frostfeather/mechanics.py) |
| `weapon:whitelakefrostfeather.expiry`<br>效果结束 | expiry | 某一层的 8 秒、叠层 0.1 秒间隔或回能 3.5 秒间隔结束 | 移除该层（不足 3 层时星烁暴伤与回能随之失效）或恢复可触发 | [expire_whitelake](../../src/gi_simulator/equipment/weapons/whitelake_frostfeather/mechanics.py) |

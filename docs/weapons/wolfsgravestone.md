# weapon:wolfsgravestone 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:wolfsgravestone.attack`<br>如狼般狩猎者·攻击力 | buffs | 常驻 | 装备者的攻击力按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/wolfs_gravestone/mechanics.py) |
| `weapon:wolfsgravestone.party_attack`<br>如狼般狩猎者·全队攻击力 | hit | 装备者在场时攻击命中生命值低于 30% 的敌人（由显式输入 enemy_low_hp=True 指定；按帧战斗暂不支持敌人生命值追踪）且不在 30 秒冷却中 | 全队攻击力按精炼提升，持续 12 秒，触发后进入 30 秒冷却 | [trigger_party_buff](../../src/gi_simulator/equipment/weapons/wolfs_gravestone/mechanics.py) |
| `weapon:wolfsgravestone.expiry`<br>冷却结束 | expiry | 30 秒冷却结束 | 恢复可触发全队攻击力加成 | [expire_wolfs_gravestone](../../src/gi_simulator/equipment/weapons/wolfs_gravestone/mechanics.py) |

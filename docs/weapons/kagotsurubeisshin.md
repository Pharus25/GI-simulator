# weapon:kagotsurubeisshin 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:kagotsurubeisshin.attack`<br>澄澄一心传·攻击力提升 | on_hit / collect | 装备者在前台以普通攻击、重击或下落攻击命中敌人且不在 8 秒限频内 | 获得 15% 攻击力提升，持续 8 秒（随面板快照），并进入 8 秒限频 | [trigger_hewing_gale](../../src/gi_simulator/equipment/weapons/kagotsurube_isshin/mechanics.py) |
| `weapon:kagotsurubeisshin.damage`<br>澄澄一心传·切落风 | on_hit / battle | 触发「澄澄一心传」后 1 帧（在触发帧锁面板，含刚获得的 15% 攻击力加成） | 造成 180% 攻击力的物理范围伤害 | [hewing_gale_damage](../../src/gi_simulator/equipment/weapons/kagotsurube_isshin/mechanics.py) |
| `weapon:kagotsurubeisshin.expiry`<br>状态与限频结束 | expiry | 8 秒攻击力提升或 8 秒限频结束 | 移除攻击力提升或恢复可触发状态 | [expire_in_place](../../src/gi_simulator/equipment/weapons/kagotsurube_isshin/mechanics.py) |

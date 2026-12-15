# weapon:filletblade 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:filletblade.proc`<br>决 | on_hit / on_reaction_damage | 装备者在场时攻击命中敌人（含反应伤害，伤害为 0 不触发）、不在冷却中，且 50% 概率判定成功（武器设为必定触发 always_proc 时跳过概率判定；概率失败不进入冷却） | 触发当帧锁面板，1 帧后对被命中敌人造成 240%/280%/320%/360%/400% 攻击力的物理伤害，并进入 15/14/13/12/11 秒冷却 | [trigger_proc](../../src/gi_simulator/equipment/weapons/fillet_blade/mechanics.py) |
| `weapon:filletblade.expiry`<br>决冷却结束 | expiry | 15/14/13/12/11 秒冷却结束 | 冷却就绪，可再次触发 | [expire_in_place](../../src/gi_simulator/equipment/weapons/fillet_blade/mechanics.py) |

# artifact:retracingbolide 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:retracingbolide.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 护盾强效 +35%（按受保护角色读取；gcsim 为全队护盾的全局加成） | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:retracingbolide.shielded_bonus`<br>护盾庇护下普攻 / 重击增伤 | hit | 至少装备4件，本次普通攻击或重击命中时装备者在场且受护盾保护 | 伤害提升 40%（gcsim AttackMod，伤害结算时读取，不锁面板） | [hit_damage_bonus](../../src/gi_simulator/equipment/artifacts/retracingbolide/mechanics.py) |

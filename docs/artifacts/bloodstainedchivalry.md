# artifact:bloodstainedchivalry 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:bloodstainedchivalry.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 物理伤害加成 +25% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:bloodstainedchivalry.charged_bonus`<br>击败敌人后重击增伤 | collect | 至少装备4件，且调用方声明装备者击败了敌人（enemy_defeated；gcsim 要求由装备者击败、且装备者在场，默认不模拟敌人死亡因此不触发） | 重击伤害 +50%（体力消耗不模拟） | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/bloodstainedchivalry/mechanics.py) |

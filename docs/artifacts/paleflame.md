# artifact:paleflame 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:paleflame.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 物理伤害加成 +25% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:paleflame.stacks`<br>战技命中叠层 | hit | 至少装备4件，装备者在场时自己的元素战技命中敌人，0.3 秒一次 | 叠加一层（至多 2 层），持续时间刷新为 7 秒；层数到期时全部清除（gcsim 同） | [gain_stack](../../src/gi_simulator/equipment/artifacts/paleflame/mechanics.py) |
| `artifact:paleflame.bonus`<br>层数增益 | collect | 至少装备4件，层数大于 0 | 每层攻击力 +9%；满 2 层时二件套效果提升 100%（物理伤害再 +25%） | [collect_buffs](../../src/gi_simulator/equipment/artifacts/paleflame/mechanics.py) |

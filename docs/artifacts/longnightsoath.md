# artifact:longnightsoath 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:longnightsoath.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 下落攻击伤害 +25% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:longnightsoath.stacks`<br>永照的流辉叠层 | hit | 至少装备4件，装备者在场时自己的下落攻击 / 重击 / 元素战技命中敌人，该来源 1 秒间隔就绪 | 获得 1 / 2 / 2 层，每层独立 6 秒；已满 5 层时替换最早获得的一层（gcsim MultipleRefreshNoRemove） | [gain_stacks](../../src/gi_simulator/equipment/artifacts/longnightsoath/mechanics.py) |
| `artifact:longnightsoath.bonus`<br>下落攻击增伤 | collect | 至少装备4件，层数大于 0 | 每层下落攻击伤害 +15% | [collect_buffs](../../src/gi_simulator/equipment/artifacts/longnightsoath/mechanics.py) |

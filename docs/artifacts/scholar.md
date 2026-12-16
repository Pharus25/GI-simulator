# artifact:scholar 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:scholar.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素充能效率提高20% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:scholar.party_energy`<br>4件套拾取能量回能 | particles | 至少装备4件，装备者为当前场上角色时队伍拾取元素微粒或元素晶球，3秒冷却（gcsim 同） | 队伍中所有弓和法器角色（含装备者）恢复3点元素能量（不受充能效率影响） | [on_particles](../../src/gi_simulator/equipment/artifacts/scholar/battle.py) |

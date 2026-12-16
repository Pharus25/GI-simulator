# artifact:theexile 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:theexile.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素充能效率提高20% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:theexile.party_energy`<br>4件套施放爆发后队伍回能 | cast | 至少装备4件，装备者在场施放元素爆发，且队伍中没有正在进行的流放者回能（多名装备者共用，gcsim 同） | 爆发开始后第2、4、6秒各为其他队伍角色恢复2点元素能量（不受充能效率影响，未模拟顿帧延后） | [sample_cast](../../src/gi_simulator/equipment/artifacts/theexile/battle.py) |

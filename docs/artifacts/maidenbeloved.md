# artifact:maidenbeloved 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:maidenbeloved.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 治疗加成 +15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:maidenbeloved.party_incoming_healing`<br>4件套全队受治疗加成 | cast | 至少装备4件，装备者在场施放元素战技或元素爆发（追击动作除外） | 全队受治疗加成 +20%，持续 10 秒，不可叠加 | [grant_party_incoming_healing](../../src/gi_simulator/equipment/artifacts/maidenbeloved/mechanics.py) |

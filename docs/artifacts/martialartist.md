# artifact:martialartist 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:martialartist.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 普通攻击与重击造成的伤害提高15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:martialartist.skill_window`<br>4件套施放战技后增伤 | cast | 至少装备4件，装备者在场施放元素战技（追加动作除外） | 8秒内普通攻击和重击造成的伤害提升25%，再次施放刷新持续时间（gcsim 同，未模拟顿帧延长） | [grant_skill_window](../../src/gi_simulator/equipment/artifacts/martialartist/mechanics.py) |

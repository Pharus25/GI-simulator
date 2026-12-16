# artifact:travelingdoctor 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:travelingdoctor.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 角色受到的治疗效果提高20% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:travelingdoctor.burst_heal`<br>4件套施放爆发治疗 | cast | 至少装备4件，装备者施放元素爆发（追加动作除外；gcsim 未实现该套装） | 恢复装备者生命值上限20%的生命值（享受治疗加成与受治疗加成） | [sample_cast](../../src/gi_simulator/equipment/artifacts/travelingdoctor/battle.py) |

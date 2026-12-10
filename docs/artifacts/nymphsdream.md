# artifact:nymphsdream 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:nymphsdream.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 水元素伤害加成15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:nymphsdream.stack`<br>4件套镜中水仙 | hit | 至少装备4件，装备者为场上角色时自己的普攻、重击、下落、战技或爆发命中敌人（gcsim） | 对应攻击类型的一层开启或刷新 8 秒；五种来源各自独立 | [gain_stack](../../src/gi_simulator/equipment/artifacts/nymphs_dream/mechanics.py) |
| `artifact:nymphsdream.bonus`<br>4件套镜中水仙加成 | collect | 至少一层 | 1/2/3 层及以上：攻击力提高 7/16/25%，水元素伤害加成提高 4/9/15% | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/nymphs_dream/mechanics.py) |
| `artifact:nymphsdream.expiry`<br>层数结束 | expiry | 某一来源的 8 秒结束 | 移除该来源的一层 | [expire_nymphs_dream](../../src/gi_simulator/equipment/artifacts/nymphs_dream/mechanics.py) |

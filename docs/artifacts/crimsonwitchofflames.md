# artifact:crimsonwitchofflames 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:crimsonwitchofflames.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 火元素伤害加成15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:crimsonwitchofflames.reactions`<br>4件套反应加成 | collect | 至少装备4件 | 超载、燃烧、烈绽放伤害提高40%；蒸发、融化加成系数提高15% | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/crimson_witch/mechanics.py) |
| `artifact:crimsonwitchofflames.stacks`<br>4件套战技叠层 | cast | 至少装备4件，装备者在场施放元素战技 | 获得一层（至多三层），十秒内每层火元素伤害加成提高7.5%，再次获得时刷新 | [gain_stack](../../src/gi_simulator/equipment/artifacts/crimson_witch/mechanics.py) |
| `artifact:crimsonwitchofflames.expiry`<br>叠层结束 | expiry | 十秒内没有再次叠层 | 清除全部层数 | [expire_crimson_witch](../../src/gi_simulator/equipment/artifacts/crimson_witch/mechanics.py) |

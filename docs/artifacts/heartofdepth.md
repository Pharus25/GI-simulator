# artifact:heartofdepth 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:heartofdepth.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 水元素伤害加成15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:heartofdepth.window`<br>4件套施放战技 | cast | 至少装备4件，装备者施放元素战技（追击动作除外） | 开启或刷新十五秒窗口 | [open_window](../../src/gi_simulator/equipment/artifacts/heart_of_depth/mechanics.py) |
| `artifact:heartofdepth.attack_bonus`<br>4件套普攻重击增伤 | collect | 窗口存在 | 普通攻击与重击伤害提高30% | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/heart_of_depth/mechanics.py) |
| `artifact:heartofdepth.expiry`<br>窗口结束 | expiry | 十五秒到期 | 移除普攻重击增伤 | [expire_heart_of_depth](../../src/gi_simulator/equipment/artifacts/heart_of_depth/mechanics.py) |

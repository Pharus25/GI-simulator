# artifact:desertpavilionchronicle 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:desertpavilionchronicle.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 风元素伤害加成 +15% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:desertpavilionchronicle.window`<br>重击命中 | hit | 至少装备4件，装备者的重击命中敌人 | 开启或刷新 15 秒效果（命中后生效，gcsim 同） | [open_window](../../src/gi_simulator/equipment/artifacts/desertpavilionchronicle/mechanics.py) |
| `artifact:desertpavilionchronicle.damage_bonus`<br>普攻 / 重击 / 下落增伤 | collect | 效果持续期间 | 普通攻击、重击、下落攻击伤害 +40% | [collect_buffs](../../src/gi_simulator/equipment/artifacts/desertpavilionchronicle/mechanics.py) |
| `artifact:desertpavilionchronicle.attack_speed`<br>普通攻击速度 | battle | 效果持续期间 | 普通攻击速度 +10%（按帧战斗中只作用于接在普通攻击之后的普通攻击，同 gcsim 按普攻状态判定） | [attack_speed](../../src/gi_simulator/equipment/artifacts/desertpavilionchronicle/battle.py) |

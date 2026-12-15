# weapon:tamayurateinoohanashi 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:tamayurateinoohanashi.skill_atk`<br>好事者奔行灯 | on_cast | 装备者在场施放元素战技（后续动作不触发） | 攻击力提升 20%/25%/30%/35%/40%，持续 10 秒，再次施放刷新持续时间 | [on_skill_cast](../../src/gi_simulator/equipment/weapons/tamayuratei_no_ohanashi/mechanics.py) |

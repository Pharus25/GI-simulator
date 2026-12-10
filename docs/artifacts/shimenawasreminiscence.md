# artifact:shimenawasreminiscence 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:shimenawasreminiscence.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 攻击力 +18% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:shimenawasreminiscence.window`<br>流失能量开启增伤 | cast | 至少装备4件，装备者在场施放元素战技，元素能量 ≥ 15，且不在 10 秒窗口内 | 流失 15 点元素能量（按帧战斗在施放时扣除，gcsim 为 10 帧后），开启 10 秒窗口 | [open_window](../../src/gi_simulator/equipment/artifacts/shimenawasreminiscence/mechanics.py) |
| `artifact:shimenawasreminiscence.damage_bonus`<br>普攻 / 重击 / 下落增伤 | collect | 窗口持续期间 | 普通攻击、重击、下落攻击伤害 +50% | [collect_buffs](../../src/gi_simulator/equipment/artifacts/shimenawasreminiscence/mechanics.py) |

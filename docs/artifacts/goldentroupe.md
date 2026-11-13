# artifact:goldentroupe 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:goldentroupe.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 元素战技伤害加成20% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:goldentroupe.static_4pc`<br>4件套常驻属性 | collect | 至少装备4件 | 元素战技伤害加成25% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:goldentroupe.reserve_skill`<br>后台战技加成 | collect | 本次为战技伤害且装备者在后台或登场2秒内 | 额外提供25%元素战技伤害加成 | [collect_passive_buffs](../../src/gi_simulator/equipment/artifacts/golden_troupe/mechanics.py) |
| `artifact:goldentroupe.entry_window`<br>登场窗口 | switch | 装备者登场或退场 | 登场刷新2秒近期切人状态，退场清除该状态 | [update_switch_window](../../src/gi_simulator/equipment/artifacts/golden_troupe/mechanics.py) |

## 按帧战斗适配

时序入口：[`simulate_battle`](../../src/gi_simulator/battle/runtime.py)。数值规则继续复用上表函数；自动条件与到期在 [adapters.py](../../src/gi_simulator/battle/adapters.py) 处理。

| 机制 | 触发来源 | 状态变化 | 生命周期 | 对应验证 |
| --- | --- | --- | --- | --- |
| `artifact:goldentroupe.static_2pc` | 切人 | 元素战技伤害加成20% | 入场两秒窗口；后台动态读取 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry |
| `artifact:goldentroupe.static_4pc` | 切人 | 元素战技伤害加成25% | 入场两秒窗口；后台动态读取 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry |
| `artifact:goldentroupe.reserve_skill` | 切人 | 额外提供25%元素战技伤害加成 | 入场两秒窗口；后台动态读取 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry |
| `artifact:goldentroupe.entry_window` | 切人 | 登场刷新2秒近期切人状态，退场清除该状态 | 入场两秒窗口；后台动态读取 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry |

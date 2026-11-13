# artifact:scrolloftheheroofcindercity 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:scrolloftheheroofcindercity.nightsoul_energy`<br>夜魂迸发回能 | event | 至少装备2件且收到显式夜魂迸发事件 | 为装备者恢复6点能量 | [restore_nightsoul_energy](../../src/gi_simulator/equipment/artifacts/scroll/mechanics.py) |
| `artifact:scrolloftheheroofcindercity.reaction_bonus`<br>反应元素增伤 | event | 装备者触发反应、至少装备4件、反应包含自身元素 | 全队获得反应元素12%增伤15秒；夜魂加持额外28%增伤20秒，两档独立到期 | [grant_reaction_bonuses](../../src/gi_simulator/equipment/artifacts/scroll/mechanics.py) |

## 按帧战斗适配

时序入口：[`simulate_battle`](../../src/gi_simulator/battle/runtime.py)。数值规则继续复用上表函数；自动条件与到期在 [adapters.py](../../src/gi_simulator/battle/adapters.py) 处理。

| 机制 | 触发来源 | 状态变化 | 生命周期 | 对应验证 |
| --- | --- | --- | --- | --- |
| `artifact:scrolloftheheroofcindercity.nightsoul_energy` | 自动冻结 / 显式反应和夜魂事件 | 为装备者恢复6点能量 | 增益按来源元素刷新到期；直接回能不重复 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry, test_vodyanitsa_external_events_and_layers |
| `artifact:scrolloftheheroofcindercity.reaction_bonus` | 自动冻结 / 显式反应和夜魂事件 | 全队获得反应元素12%增伤15秒；夜魂加持额外28%增伤20秒，两档独立到期 | 增益按来源元素刷新到期；直接回能不重复 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry, test_vodyanitsa_external_events_and_layers |

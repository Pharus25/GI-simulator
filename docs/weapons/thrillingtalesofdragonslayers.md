# weapon:thrillingtalesofdragonslayers 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:thrillingtalesofdragonslayers.switch_attack`<br>切人攻击力 | switch | 装备者退场且显式冷却状态就绪 | 为登场角色赋予10秒独占攻击力提升，启动20秒冷却 | [grant_switch_attack](../../src/gi_simulator/equipment/weapons/thrilling_tales/mechanics.py) |

## 按帧战斗适配

时序入口：[`simulate_battle`](../../src/gi_simulator/battle/runtime.py)。数值规则继续复用上表函数；自动条件与到期在 [adapters.py](../../src/gi_simulator/battle/adapters.py) 处理。

| 机制 | 触发来源 | 状态变化 | 生命周期 | 对应验证 |
| --- | --- | --- | --- | --- |
| `weapon:thrillingtalesofdragonslayers.switch_attack` | 持有者退场 | 为登场角色赋予10秒独占攻击力提升，启动20秒冷却 | 10秒效果；20秒冷却 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry |

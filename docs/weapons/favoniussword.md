# weapon:favoniussword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:favoniussword.critical_particles`<br>暴击产球 | hit | 装备者在场、命中且暴击、冷却就绪；概率不足100%时须显式判定成功，显式失败始终拒绝 | 生成3个无元素微粒并启动精炼对应冷却 | [trigger_critical_particles](../../src/gi_simulator/equipment/weapons/favonius/mechanics.py) |

## 按帧战斗适配

时序入口：[`simulate_battle`](../../src/gi_simulator/battle/runtime.py)。数值规则继续复用上表函数；自动条件与到期在 [adapters.py](../../src/gi_simulator/battle/adapters.py) 处理。

| 机制 | 触发来源 | 状态变化 | 生命周期 | 对应验证 |
| --- | --- | --- | --- | --- |
| `weapon:favoniussword.critical_particles` | 前台暴击与独立随机抽样 | 生成3个无元素微粒并启动精炼对应冷却 | 按精炼冷却；粒子在拾取时分配能量 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry, test_pickup_uses_front_character_at_pickup |

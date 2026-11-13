# weapon:splendoroftranquilwaters 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:splendoroftranquilwaters.self_health`<br>自身生命变化 | health | 自身生命实际变化且显式自身触发门控就绪 | 战技增伤叠层至多3层，刷新6秒并消耗门控 | [stack_health_change_bonuses](../../src/gi_simulator/equipment/weapons/splendor/mechanics.py) |
| `weapon:splendoroftranquilwaters.teammate_health`<br>队友生命变化 | health | 其他队员生命实际变化且显式队友触发门控就绪 | 生命值提升叠层至多2层，刷新6秒并消耗门控 | [stack_health_change_bonuses](../../src/gi_simulator/equipment/weapons/splendor/mechanics.py) |
| `weapon:splendoroftranquilwaters.stack_bonuses`<br>生命与战技叠层 | collect | 读取当前两类独立层数 | 按精炼与层数提供生命值和战技伤害加成 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/splendor/mechanics.py) |
| `weapon:splendoroftranquilwaters.expiry`<br>叠层到期 | expiry | 显式指定战技或生命叠层窗口到期 | 只清除指定窗口层数并同步生命状态 | [expire_splendor](../../src/gi_simulator/equipment/weapons/splendor/mechanics.py) |

## 按帧战斗适配

时序入口：[`simulate_battle`](../../src/gi_simulator/battle/runtime.py)。数值规则继续复用上表函数；自动条件与到期在 [adapters.py](../../src/gi_simulator/battle/adapters.py) 处理。

| 机制 | 触发来源 | 状态变化 | 生命周期 | 对应验证 |
| --- | --- | --- | --- | --- |
| `weapon:splendoroftranquilwaters.self_health` | 生命变化批次 | 战技增伤叠层至多3层，刷新6秒并消耗门控 | 两类0.2秒门控；各自层数窗口到期 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry |
| `weapon:splendoroftranquilwaters.teammate_health` | 生命变化批次 | 生命值提升叠层至多2层，刷新6秒并消耗门控 | 两类0.2秒门控；各自层数窗口到期 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry |
| `weapon:splendoroftranquilwaters.stack_bonuses` | 生命变化批次 | 按精炼与层数提供生命值和战技伤害加成 | 两类0.2秒门控；各自层数窗口到期 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry |
| `weapon:splendoroftranquilwaters.expiry` | 生命变化批次 | 只清除指定窗口层数并同步生命状态 | 两类0.2秒门控；各自层数窗口到期 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry |

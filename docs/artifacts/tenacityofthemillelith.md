# artifact:tenacityofthemillelith 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:tenacityofthemillelith.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 生命值提升20% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:tenacityofthemillelith.skill_hit`<br>战技命中增益 | hit | 元素战技命中且显式0.5秒门控就绪 | 全队获得独占20%攻击力及30%护盾强效，持续3秒 | [trigger_skill_hit](../../src/gi_simulator/equipment/artifacts/tenacity/mechanics.py) |

## 按帧战斗适配

时序入口：[`simulate_battle`](../../src/gi_simulator/battle/runtime.py)。数值规则继续复用上表函数；自动条件与到期在 [adapters.py](../../src/gi_simulator/battle/adapters.py) 处理。

| 机制 | 触发来源 | 状态变化 | 生命周期 | 对应验证 |
| --- | --- | --- | --- | --- |
| `artifact:tenacityofthemillelith.static_2pc` | 技能命中 | 生命值提升20% | 0.5秒门控；三秒队伍增益刷新 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry |
| `artifact:tenacityofthemillelith.skill_hit` | 技能命中 | 全队获得独占20%攻击力及30%护盾强效，持续3秒 | 0.5秒门控；三秒队伍增益刷新 | [test_battle.py](../../tests/test_battle.py): test_equipment_timed_triggers_and_expiry |

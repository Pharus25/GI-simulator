# weapon:twinnephrite 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:twinnephrite.atk`<br>奔袭战术 | hit / collect | 装备者本人在场命中且击败敌人（显式输入 enemy_defeated=True，用后消费；按帧战斗单目标模型不会自动触发；移动速度不模拟；卡肉不延长） | 15 秒内攻击力提升 12%/14%/16%/18%/20%，重复触发刷新持续时间（不叠层） | [trigger_defeat_atk](../../src/gi_simulator/equipment/weapons/twin_nephrite/mechanics.py) |
| `weapon:twinnephrite.expiry`<br>奔袭战术结束 | expiry | 15 秒持续时间结束 | 攻击力加成失效 | [expire_twin_nephrite](../../src/gi_simulator/equipment/weapons/twin_nephrite/mechanics.py) |

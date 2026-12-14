# weapon:blackclifflongsword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:blackclifflongsword.attack`<br>乘胜追击 | hit | 装备者本人在场命中且击败敌人（显式输入 enemy_defeated=True，用后消费；按帧战斗单目标模型不会自动触发） | 攻击力按精炼提升，至多 3 层，每层独立持续 30 秒，满 3 层时覆盖最早一层 | [trigger_defeat_stack](../../src/gi_simulator/equipment/weapons/blackcliff/mechanics.py) |
| `weapon:blackclifflongsword.expiry`<br>层数到期 | expiry | 单层 30 秒持续时间结束 | 对应层数失效 | [expire_blackcliff](../../src/gi_simulator/equipment/weapons/blackcliff/mechanics.py) |

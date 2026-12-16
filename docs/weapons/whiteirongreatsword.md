# weapon:whiteirongreatsword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:whiteirongreatsword.heal`<br>收割 | hit | 装备者本人在场命中且击败敌人（显式输入 enemy_defeated=True，用后消费；按帧战斗单目标模型不会自动触发） | 按装备者生命值上限的 8%/10%/12%/14%/16% 恢复装备者自身生命值 | [trigger_defeat_heal](../../src/gi_simulator/equipment/weapons/white_iron_greatsword/mechanics.py) |

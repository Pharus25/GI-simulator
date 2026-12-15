# weapon:skyridergreatsword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:skyridergreatsword.stacks`<br>勇气 | on_hit / collect | 装备者在场时，普通攻击或重击命中敌人，每 0.5 秒至多触发一次 | 叠加一层（至多 4 层，共用 6 秒并在每次触发时刷新），每层提高 6%/7%/8%/9%/10% 攻击力 | [gain_stack](../../src/gi_simulator/equipment/weapons/skyrider_greatsword/mechanics.py) |
| `weapon:skyridergreatsword.expiry`<br>效果或限频结束 | expiry | 6 秒持续时间或 0.5 秒限频结束 | 清空层数或恢复可触发状态 | [expire_skyrider_greatsword](../../src/gi_simulator/equipment/weapons/skyrider_greatsword/mechanics.py) |

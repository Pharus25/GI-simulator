# weapon:royalgreatsword 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:royalgreatsword.stacks`<br>宗室大剑·专注 | on_hit / on_reaction_damage / collect | 装备者造成非零伤害（含后台与剧变反应）；未暴击时每 0.3 秒至多叠 1 层，暴击时立即清空（不受限频限制也不启动限频） | 未暴击叠加一层暴击率（至多 5 层，无持续时间）；暴击后移除全部层数 | [handle_hit](../../src/gi_simulator/equipment/weapons/royal/mechanics.py) |
| `weapon:royalgreatsword.expiry`<br>限频结束 | expiry | 0.3 秒限频结束 | 恢复可叠层状态 | [expire_in_place](../../src/gi_simulator/equipment/weapons/royal/mechanics.py) |

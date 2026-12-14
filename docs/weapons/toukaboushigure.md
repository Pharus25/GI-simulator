# weapon:toukaboushigure 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:toukaboushigure.debuff`<br>怪谭·时雨心地一本足·施加纸伞作祟 | on_hit / on_reaction_damage | 装备者任意伤害命中敌人（含后台与独立反应伤害）且不在 15 秒限频内；触发段本身不吃加成 | 施加「纸伞作祟」状态持续 10 秒，并进入 15 秒限频 | [trigger_parasol](../../src/gi_simulator/equipment/weapons/toukabou_shigure/mechanics.py) |
| `weapon:toukaboushigure.damage_bonus`<br>怪谭·时雨心地一本足·伤害提升 | collect | 处于「纸伞作祟」状态期间（不限伤害类型、不限前后台） | 装备者造成的伤害提升指定比例（命中时实时读取，不随锁面板冻结） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/toukabou_shigure/mechanics.py) |
| `weapon:toukaboushigure.defeat_reset`<br>怪谭·时雨心地一本足·击败重置 | on_hit | 「纸伞作祟」持续期间显式输入 enemy_defeated=True（按帧战斗单目标模型不会自动触发） | 清除限频并清除「纸伞作祟」状态 | [trigger_parasol](../../src/gi_simulator/equipment/weapons/toukabou_shigure/mechanics.py) |
| `weapon:toukaboushigure.expiry`<br>状态与限频结束 | expiry | 10 秒「纸伞作祟」或 15 秒限频结束 | 移除「纸伞作祟」状态或恢复可触发状态 | [expire_in_place](../../src/gi_simulator/equipment/weapons/toukabou_shigure/mechanics.py) |

# weapon:vortexvanquisher 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:vortexvanquisher.shield_strength`<br>金璋皇极·护盾强效 | buffs | 常驻 | 装备者的护盾强效按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/golden_majesty.py) |
| `weapon:vortexvanquisher.stacks`<br>金璋皇极 | hit | 装备者在场时自己的攻击命中敌人（每 0.3 秒至多一次） | 攻击力每层按精炼提升，至多 5 层，共用 8 秒持续时间并刷新 | [gain_stack](../../src/gi_simulator/equipment/weapons/golden_majesty.py) |
| `weapon:vortexvanquisher.shielded`<br>金璋皇极·护盾庇护 | hit | 装备者在场且处于护盾庇护下（ActionRequest.shielded；按帧战斗由护盾系统判定） | 层数提供的攻击力提升翻倍 | [shielded_buffs](../../src/gi_simulator/equipment/weapons/golden_majesty.py) |
| `weapon:vortexvanquisher.expiry`<br>叠层结束 | expiry | 8 秒持续时间或 0.3 秒叠层间隔结束 | 清除层数或恢复可叠层 | [expire_golden_majesty](../../src/gi_simulator/equipment/weapons/golden_majesty.py) |

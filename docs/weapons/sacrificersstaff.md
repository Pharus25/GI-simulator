# weapon:sacrificersstaff 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:sacrificersstaff.skill_hit`<br>未染的觖望 | hit | 装备者的元素战技命中敌人（后台也可触发，无限频；触发本次命中不吃新叠层） | 获得 1 层「未染的觖望」，至多 3 层，持续 6 秒（刷新整体持续时间）；每层攻击力与元素充能效率按精炼提升 | [on_skill_hit](../../src/gi_simulator/equipment/weapons/sacrificers_staff/mechanics.py) |
| `weapon:sacrificersstaff.expiry`<br>效果到期 | expiry | 6 秒持续时间结束 | 清空层数 | [expire_sacrificers_staff](../../src/gi_simulator/equipment/weapons/sacrificers_staff/mechanics.py) |

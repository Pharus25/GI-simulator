# weapon:prototypecrescent 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:prototypecrescent.attack`<br>离簇不归 | hit / collect | 装备者在前台，重击（非反应伤害）命中且命中要害（action.params.weakspot == 1 或显式输入 weak_point_hit=True） | 攻击力按精炼提升 36%/45%/54%/63%/72%，持续 10 秒，再次触发刷新（10% 移动速度不模拟） | [trigger_weak_point](../../src/gi_simulator/equipment/weapons/prototype_crescent/mechanics.py) |
| `weapon:prototypecrescent.expiry`<br>效果结束 | expiry | 10 秒持续时间结束 | 清除攻击力加成 | [expire_in_place](../../src/gi_simulator/equipment/weapons/prototype_crescent/mechanics.py) |

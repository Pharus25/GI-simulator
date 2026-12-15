# weapon:alleyhunter 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:alleyhunter.damage`<br>街巷伏击 | collect / party_switch | 装备者处于后台时从第 1 帧（或退场后每 60 帧）起每秒获得 1 层；换上场超过 4 秒（240 帧）后每 60 帧流失 2 层；命中时实时读取层数 | 每层按精炼提高 2%/2.5%/3%/3.5%/4% 造成的伤害，至多 10 层（20%/25%/30%/35%/40%） | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/alley_hunter/mechanics.py) |

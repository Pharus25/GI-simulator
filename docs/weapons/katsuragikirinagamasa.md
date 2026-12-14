# weapon:katsuragikirinagamasa 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:katsuragikirinagamasa.skill`<br>名士振舞 | buffs | 装备者的元素战技伤害 | 元素战技造成的伤害提升 6%/7.5%/9%/10.5%/12% | [skill_buffs](../../src/gi_simulator/equipment/weapons/katsuragikiri_nagamasa/mechanics.py) |
| `weapon:katsuragikirinagamasa.energy`<br>名士振舞·能量流转 | on_hit | 装备者的元素战技伤害命中（含后台），10 秒一次 | 立即流失 3 点元素能量，并在命中后第 2、4、6 秒各恢复 3/3.5/4/4.5/5 点元素能量（切人后照常执行） | [trigger_energy_cycle](../../src/gi_simulator/equipment/weapons/katsuragikiri_nagamasa/mechanics.py) |
| `weapon:katsuragikirinagamasa.expiry`<br>限频结束 | expiry | 10 秒限频结束 | 恢复可触发状态 | [expire_in_place](../../src/gi_simulator/equipment/weapons/katsuragikiri_nagamasa/mechanics.py) |

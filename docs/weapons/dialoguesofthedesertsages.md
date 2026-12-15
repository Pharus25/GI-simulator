# weapon:dialoguesofthedesertsages 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:dialoguesofthedesertsages.energy`<br>均衡的原理 | on_party_healing | 装备者进行治疗（含满血溢出治疗，与 gcsim OnHeal 一致；后台也可触发），10 秒一次 | 为装备者恢复 8/10/12/14/16 点元素能量 | [on_healing](../../src/gi_simulator/equipment/weapons/dialogues_of_the_desert_sages/mechanics.py) |
| `weapon:dialoguesofthedesertsages.expiry`<br>限频结束 | expiry | 10 秒限频结束 | 恢复可触发状态 | [expire_in_place](../../src/gi_simulator/equipment/weapons/dialogues_of_the_desert_sages/mechanics.py) |

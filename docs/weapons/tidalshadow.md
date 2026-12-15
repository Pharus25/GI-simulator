# weapon:tidalshadow 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:tidalshadow.atk_boost`<br>巡航的白浪 | on_party_healing | 装备者受到治疗（含满血溢出治疗与治疗量为 0 的治疗结算，与 gcsim OnHeal 一致；后台也可触发） | 攻击力提升 24%/30%/36%/42%/48%，持续 8 秒，再次触发刷新持续时间 | [on_healed](../../src/gi_simulator/equipment/weapons/tidal_shadow/mechanics.py) |

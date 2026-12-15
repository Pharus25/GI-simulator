# weapon:songofstillness 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:songofstillness.dmg_bonus`<br>深海弦振 | on_party_healing | 装备者受到治疗（不检查实际回复量，满血时的治疗与后台均触发） | 造成的伤害提升 16%～32%，持续 8 秒，再次触发刷新 | [on_healing](../../src/gi_simulator/equipment/weapons/song_of_stillness/mechanics.py) |

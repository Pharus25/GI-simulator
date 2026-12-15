# weapon:etherlightspindlelute 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:etherlightspindlelute.em`<br>最后的歌者 | cast / collect_buffs | 装备者在场施放元素战技 | 元素精通提升，持续 20 秒，再次施放刷新持续时间 | [on_skill_cast](../../src/gi_simulator/equipment/weapons/etherlight_spindle_lute/mechanics.py) |
| `weapon:etherlightspindlelute.expiry`<br>效果结束 | expiry | 20 秒持续时间结束 | 移除元素精通提升效果 | [expire_etherlight_spindle_lute](../../src/gi_simulator/equipment/weapons/etherlight_spindle_lute/mechanics.py) |

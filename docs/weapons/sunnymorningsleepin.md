# weapon:sunnymorningsleepin 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:sunnymorningsleepin.swirl`<br>扩散后元素精通 | event | 装备者在场触发扩散或星扩散 | 六秒内元素精通按精炼提升 | [on_swirl](../../src/gi_simulator/equipment/weapons/sunny_morning_sleep_in/mechanics.py) |
| `weapon:sunnymorningsleepin.skill`<br>战技命中后元素精通 | hit | 装备者在场时元素战技命中敌人 | 九秒内元素精通按精炼提升 | [on_hit](../../src/gi_simulator/equipment/weapons/sunny_morning_sleep_in/mechanics.py) |
| `weapon:sunnymorningsleepin.burst`<br>爆发命中后元素精通 | hit | 装备者在场时元素爆发命中敌人 | 三十秒内元素精通按精炼提升 | [on_hit](../../src/gi_simulator/equipment/weapons/sunny_morning_sleep_in/mechanics.py) |
| `weapon:sunnymorningsleepin.expiry`<br>效果结束 | expiry | 对应持续时间结束 | 清除对应元素精通提升 | [expire_sunny_morning](../../src/gi_simulator/equipment/weapons/sunny_morning_sleep_in/mechanics.py) |

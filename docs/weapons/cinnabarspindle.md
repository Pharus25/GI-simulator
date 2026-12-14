# weapon:cinnabarspindle 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:cinnabarspindle.damage`<br>无垢之心 | party_hit | 装备者自身元素战技伤害命中敌人（含后台命中）且不在 1.5 秒限频内 | 按命中时实时防御力的指定比例提升元素战技基础伤害；首次命中开启 0.1 秒（6 帧）窗口，窗口结束进入 1.5 秒限频 | [cinnabar_hit](../../src/gi_simulator/equipment/weapons/cinnabar_spindle/mechanics.py) |
| `weapon:cinnabarspindle.window_expiry`<br>加成窗口结束 | expiry | 元素战技命中开启的 0.1 秒窗口结束 | 关闭加成窗口并进入 1.5 秒限频 | [expire_in_place](../../src/gi_simulator/equipment/weapons/cinnabar_spindle/mechanics.py) |
| `weapon:cinnabarspindle.icd_expiry`<br>限频结束 | expiry | 1.5 秒限频结束 | 恢复可触发状态 | [expire_in_place](../../src/gi_simulator/equipment/weapons/cinnabar_spindle/mechanics.py) |

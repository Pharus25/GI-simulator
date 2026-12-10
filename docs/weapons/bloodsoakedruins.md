# weapon:bloodsoakedruins 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:bloodsoakedruins.burst`<br>爆发后月感电增伤 | on_cast / prepare_reaction_damage | 装备者施放元素爆发后 3.5 秒内 | 装备者参与的月感电反应伤害按精炼提升 | [lunar_modifiers](../../src/gi_simulator/equipment/weapons/bloodsoaked_ruins/mechanics.py) |
| `weapon:bloodsoakedruins.requiem`<br>荒落的挽歌 | event / collect | 装备者触发月感电反应 | 暴击伤害按精炼提升，持续 6 秒 | [on_lunar_charged](../../src/gi_simulator/equipment/weapons/bloodsoaked_ruins/mechanics.py) |
| `weapon:bloodsoakedruins.energy`<br>荒落的挽歌·元素能量 | event | 同上，且 14 秒限频就绪 | 为装备者恢复元素能量 | [on_lunar_charged](../../src/gi_simulator/equipment/weapons/bloodsoaked_ruins/mechanics.py) |
| `weapon:bloodsoakedruins.expiry`<br>效果结束与限频恢复 | expiry | 爆发窗口、荒落的挽歌或限频时间结束 | 移除效果或恢复可触发状态 | [expire_bloodsoaked](../../src/gi_simulator/equipment/weapons/bloodsoaked_ruins/mechanics.py) |

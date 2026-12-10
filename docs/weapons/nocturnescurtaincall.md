# weapon:nocturnescurtaincall 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:nocturnescurtaincall.hp`<br>生命值上限 | collect | 装备即生效 | 按精炼提高生命值上限 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/nocturnes_curtain_call/mechanics.py) |
| `weapon:nocturnescurtaincall.wine`<br>丰饶海的神酒 | event / on_reaction_damage | 装备者触发月曜反应，或对敌人造成月曜反应伤害（后台也可触发） | 获得 12 秒丰饶海的神酒：生命值上限进一步提高，月曜反应伤害的暴击伤害提升 | [gain_wine](../../src/gi_simulator/equipment/weapons/nocturnes_curtain_call/mechanics.py) |
| `weapon:nocturnescurtaincall.energy`<br>元素能量 | event / on_reaction_damage | 同上，且 18 秒限频就绪 | 为装备者恢复元素能量 | [gain_wine](../../src/gi_simulator/equipment/weapons/nocturnes_curtain_call/mechanics.py) |
| `weapon:nocturnescurtaincall.crit`<br>丰饶海的神酒·暴击伤害 | prepare_reaction_damage | 神酒存在，装备者参与的月曜反应伤害 | 该贡献者的暴击伤害按精炼提升 | [lunar_modifiers](../../src/gi_simulator/equipment/weapons/nocturnes_curtain_call/mechanics.py) |
| `weapon:nocturnescurtaincall.expiry`<br>效果结束与限频恢复 | expiry | 神酒或限频时间结束 | 移除效果或恢复可触发状态 | [expire_nocturnes](../../src/gi_simulator/equipment/weapons/nocturnes_curtain_call/mechanics.py) |

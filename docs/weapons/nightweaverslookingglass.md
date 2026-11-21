# weapon:nightweaverslookingglass 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:nightweaverslookingglass.prayer`<br>终北圣言 | on_hit / collect | 装备者的元素战技造成水元素或草元素伤害（后台也可触发） | 元素精通按精炼提升，持续 4.5 秒 | [on_skill_hit](../../src/gi_simulator/equipment/weapons/nightweavers_looking_glass/mechanics.py) |
| `weapon:nightweaverslookingglass.verse`<br>朔月诗篇 | event / collect | 队伍角色触发月绽放反应 | 元素精通按精炼提升，持续 10 秒 | [on_lunar_bloom](../../src/gi_simulator/equipment/weapons/nightweavers_looking_glass/mechanics.py) |
| `weapon:nightweaverslookingglass.bloom`<br>绽放类反应增伤 | prepare_reaction_damage | 终北圣言与朔月诗篇同时存在 | 队伍的绽放、超绽放 / 烈绽放、月绽放伤害按精炼提升（不叠加） | [bloom_modifiers](../../src/gi_simulator/equipment/weapons/nightweavers_looking_glass/mechanics.py) |
| `weapon:nightweaverslookingglass.expiry`<br>效果结束 | expiry | 终北圣言或朔月诗篇时间结束 | 移除对应效果 | [expire_nightweavers](../../src/gi_simulator/equipment/weapons/nightweavers_looking_glass/mechanics.py) |

# weapon:forgedbythegoldenmelody 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:forgedbythegoldenmelody.movement`<br>谐律乐章 | battle_init / periodic / collect | 战斗开始即奏响攻击力乐章，每 10 秒按攻击力 → 元素精通 → 星烁反应伤害顺序切换（后台生效） | 10 秒内攻击力提升 18%/22.5%/27%/31.5%/36% / 元素精通提升 120/150/180/210/240 点 / 星烁反应伤害（含直接星烁伤害）提升 28%/35%/42%/49%/56% | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/forged_by_the_golden_melody/mechanics.py) |
| `weapon:forgedbythegoldenmelody.contrapuntal`<br>谐律乐章·复调 | on_event / collect | 装备者触发星超导或星扩散反应（不含直接星烁伤害），且 12 秒限频就绪（后台也可触发） | 获得持续 12 秒、与触发时当前乐章类型相同的「谐律乐章·复调」，可与当前乐章叠加；每 12 秒至多触发一次 | [on_reaction](../../src/gi_simulator/equipment/weapons/forged_by_the_golden_melody/mechanics.py) |
| `weapon:forgedbythegoldenmelody.expiry`<br>复调与冷却结束 | expiry | 12 秒复调持续时间或 12 秒触发冷却结束 | 复调增益失效或触发冷却重置 | [expire_in_place](../../src/gi_simulator/equipment/weapons/forged_by_the_golden_melody/mechanics.py) |

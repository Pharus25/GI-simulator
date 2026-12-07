# weapon:cranesechoingcall 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:cranesechoingcall.plunge_buff`<br>云笈降真要诀 | buffs | 装备者下落攻击命中敌人后 20 秒内，作用于队伍中所有角色（命中时实时读取） | 提高全队下落攻击造成的伤害 | [party_plunge_buffs](../../src/gi_simulator/equipment/weapons/cranes_echoing_call/mechanics.py) |
| `weapon:cranesechoingcall.on_damage`<br>云笈降真要诀·命中触发 | on_party_damage | 队伍中任意角色的下落攻击命中敌人（装备者自身命中另开启/刷新 20 秒全队增伤；回能每 0.7 秒至多一次，后台亦可） | 装备者命中时开启全队下落增伤；任意队员命中时为装备者恢复元素能量 | [observe_plunge_damage](../../src/gi_simulator/equipment/weapons/cranes_echoing_call/mechanics.py) |
| `weapon:cranesechoingcall.expiry`<br>云笈降真要诀·到期与冷却 | expiry | 20 秒全队下落增伤结束或 0.7 秒回能间隔结束 | 移除全队下落增伤或恢复回能触发资格 | [expire_cranes_echoing_call](../../src/gi_simulator/equipment/weapons/cranes_echoing_call/mechanics.py) |

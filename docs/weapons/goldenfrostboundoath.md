# weapon:goldenfrostboundoath 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:goldenfrostboundoath.defense`<br>与君致意的黎明·防御力 | buffs | 常驻 | 防御力按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/golden_frostbound_oath/mechanics.py) |
| `weapon:goldenfrostboundoath.trigger`<br>霜妖精的报恩 | hit / on_reaction_damage | 装备者的元素战技或月结晶攻击命中敌人（后台亦可，触发本次命中不吃增益） | 获得 6 秒「霜妖精的报恩」：自身岩伤与月结晶反应伤害按精炼提升；若存在月笼则触发队伍效果 | [trigger_on_skill_or_lunar_hit](../../src/gi_simulator/equipment/weapons/golden_frostbound_oath/mechanics.py) |
| `weapon:goldenfrostboundoath.team`<br>霜妖精的恶戏 | party_buffs | 「霜妖精的报恩」期间存在月笼（每秒检测一次，每次持续 2 秒） | 队伍中其他角色岩伤与月结晶反应伤害按精炼提升 | [party_mischief_buffs](../../src/gi_simulator/equipment/weapons/golden_frostbound_oath/mechanics.py) |
| `weapon:goldenfrostboundoath.expiry`<br>效果结束 | expiry | 6 秒自身持续时间或 2 秒队伍持续时间结束 | 清除对应增益状态 | [expire_golden_frostbound_oath](../../src/gi_simulator/equipment/weapons/golden_frostbound_oath/mechanics.py) |

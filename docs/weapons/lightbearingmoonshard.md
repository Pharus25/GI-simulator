# weapon:lightbearingmoonshard 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:lightbearingmoonshard.defense`<br>防御力提升 | collect | 装备时 | 防御力按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/lightbearing_moonshard/mechanics.py) |
| `weapon:lightbearingmoonshard.skill`<br>战技后月结晶增伤 | on_cast / prepare_reaction_damage | 装备者在场施放元素战技后 5 秒内（gcsim：施放时装备者须为当前场上角色） | 装备者参与的月结晶反应伤害（含直接月结晶）按精炼提升 | [lunar_modifiers](../../src/gi_simulator/equipment/weapons/lightbearing_moonshard/mechanics.py) |
| `weapon:lightbearingmoonshard.expiry`<br>效果结束 | expiry | 战技后 5 秒窗口结束 | 移除月结晶增伤 | [expire_moonshard](../../src/gi_simulator/equipment/weapons/lightbearing_moonshard/mechanics.py) |

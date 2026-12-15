# weapon:rainbowserpentsrainbow 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:rainbowserpentsrainbow.off_field_atk`<br>圣座外的星语 | on_hit / on_reaction_damage / collect | 装备者处于队伍后台时，装备者的攻击命中敌人（含装备者触发的反应伤害，不含超绽放、烈绽放） | 8 秒内攻击力提升 28%/35%/42%/49%/56%，再次触发刷新持续时间 | [trigger_atk](../../src/gi_simulator/equipment/weapons/rainbow_serpents_rainbow/mechanics.py) |
| `weapon:rainbowserpentsrainbow.expiry`<br>圣座外的星语结束 | expiry | 8 秒持续时间结束 | 移除攻击力加成 | [expire_in_place](../../src/gi_simulator/equipment/weapons/rainbow_serpents_rainbow/mechanics.py) |

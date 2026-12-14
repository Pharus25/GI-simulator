# weapon:thealleyflash 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:thealleyflash.damage_bonus`<br>街巷游侠 | buffs | 装备者未处于受击失效期 | 造成的伤害按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/the_alley_flash/mechanics.py) |
| `weapon:thealleyflash.lockout`<br>街巷游侠·失效 | health | 装备者受到伤害（动作带 incoming_damage，扣除护盾后仍扣血；自身扣血不算） | 伤害提升效果失效 5 秒，失效期间再次受伤则刷新持续时间 | [observe_damage_taken](../../src/gi_simulator/equipment/weapons/the_alley_flash/mechanics.py) |
| `weapon:thealleyflash.expiry`<br>失效结束 | expiry | 5 秒失效时间结束 | 恢复伤害提升效果 | [expire_the_alley_flash](../../src/gi_simulator/equipment/weapons/the_alley_flash/mechanics.py) |

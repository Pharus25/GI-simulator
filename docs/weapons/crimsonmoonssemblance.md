# weapon:crimsonmoonssemblance 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:crimsonmoonssemblance.bond`<br>烬日之影·生命之契 | hit | 装备者在场时重击命中敌人（14 秒一次） | 赋予生命值上限 25% 的生命之契 | [grant_bond](../../src/gi_simulator/equipment/weapons/crimson_moons_semblance/mechanics.py) |
| `weapon:crimsonmoonssemblance.damage`<br>烬日之影·增伤 | hit | 装备者具有生命之契；生命之契 ≥ 生命值上限的 30% | 造成的伤害按精炼提升；达到 30% 时进一步提升 | [bond_buffs](../../src/gi_simulator/equipment/weapons/crimson_moons_semblance/mechanics.py) |
| `weapon:crimsonmoonssemblance.expiry`<br>触发间隔结束 | expiry | 14 秒间隔结束 | 重击命中可再次赋予生命之契 | [expire_crimson_moon](../../src/gi_simulator/equipment/weapons/crimson_moons_semblance/mechanics.py) |

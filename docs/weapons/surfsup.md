# weapon:surfsup 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:surfsup.hp`<br>生命值上限 | buffs | 装备 | 生命值上限按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/surfs_up/mechanics.py) |
| `weapon:surfsup.window`<br>炽夏 | cast | 装备者在场施放元素战技（15 秒一次） | 14 秒内获得 4 层炽夏，每层普通攻击伤害按精炼提升 | [on_cast](../../src/gi_simulator/equipment/weapons/surfs_up/mechanics.py) |
| `weapon:surfsup.lose`<br>移除炽夏 | hit | 持续期间装备者在场普通攻击命中（1.5 秒一次） | 移除 1 层炽夏 | [on_hit](../../src/gi_simulator/equipment/weapons/surfs_up/mechanics.py) |
| `weapon:surfsup.gain`<br>增加炽夏 | event | 持续期间装备者在场触发蒸发（1.5 秒一次） | 增加 1 层炽夏（至多 4 层） | [on_vaporize](../../src/gi_simulator/equipment/weapons/surfs_up/mechanics.py) |
| `weapon:surfsup.expiry`<br>效果结束 | expiry | 持续时间、限频或溢出层结束 | 清除炽夏 / 恢复触发 / 回到 4 层 | [expire_in_place](../../src/gi_simulator/equipment/weapons/surfs_up/mechanics.py) |

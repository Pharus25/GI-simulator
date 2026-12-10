# weapon:athameartis 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:athameartis.burst_crit_damage`<br>元素爆发暴击伤害 | hit | 装备者的元素爆发伤害 | 元素爆发造成的暴击伤害按精炼提升 | [burst_crit_damage](../../src/gi_simulator/equipment/weapons/athame_artis/mechanics.py) |
| `weapon:athameartis.self_attack`<br>白昼之刃·自身攻击力 | hit | 装备者的元素爆发命中敌人（前后台均触发） | 获得白昼之刃，攻击力按精炼提升，持续 3 秒（刷新）；魔导·秘仪时额外提升 75% | [trigger_blade](../../src/gi_simulator/equipment/weapons/athame_artis/mechanics.py) |
| `weapon:athameartis.party_attack`<br>白昼之刃·队友攻击力 | hit | 白昼之刃持续期间每 60 帧（含触发当帧）检查当前场上角色非装备者 | 使该当前场上角色攻击力按精炼提升，持续 3 秒（按帧战斗有魔导·秘仪时为 2 秒）；魔导·秘仪时额外提升 75% | [trigger_blade](../../src/gi_simulator/equipment/weapons/athame_artis/mechanics.py) |
| `weapon:athameartis.expiry`<br>白昼之刃结束 | expiry | 3 秒状态窗口结束 | 清除自身攻击力加成并停止后续周期刷新 | [expire_athame_artis](../../src/gi_simulator/equipment/weapons/athame_artis/mechanics.py) |

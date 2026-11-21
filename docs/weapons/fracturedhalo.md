# weapon:fracturedhalo 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:fracturedhalo.attack`<br>攻击力提升 | on_cast / collect | 装备者施放元素战技或元素爆发后 20 秒内 | 按精炼提高装备者攻击力 | [open_window](../../src/gi_simulator/equipment/weapons/fractured_halo/mechanics.py) |
| `weapon:fracturedhalo.edict`<br>流电圣敕 | event | 攻击力提升期间装备者创造护盾（护盾事件） | 获得 20 秒流电圣敕 | [grant_edict](../../src/gi_simulator/equipment/weapons/fractured_halo/mechanics.py) |
| `weapon:fracturedhalo.edict_bonus`<br>流电圣敕·月感电增伤 | prepare_reaction_damage | 流电圣敕存在，队伍角色造成月感电伤害（含直接月感电） | 按精炼提升月感电反应伤害 | [lunar_modifiers](../../src/gi_simulator/equipment/weapons/fractured_halo/mechanics.py) |
| `weapon:fracturedhalo.expiry`<br>效果结束 | expiry | 攻击力提升或流电圣敕时间结束 | 移除对应效果 | [expire_fractured_halo](../../src/gi_simulator/equipment/weapons/fractured_halo/mechanics.py) |

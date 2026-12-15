# weapon:mitternachtswaltz 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:mitternachtswaltz.skill_dmg`<br>极夜二重奏·元素战技增伤 | on_hit / collect | 装备者在前台以普通攻击命中敌人（装备者任意命中都占用限频：同帧及下一帧只处理第一次命中，同 gcsim） | 5 秒内元素战技造成的伤害提升 20%/25%/30%/35%/40%，再次触发刷新持续时间（命中时实时读取） | [on_weapon_hit](../../src/gi_simulator/equipment/weapons/mitternachtswaltz/mechanics.py) |
| `weapon:mitternachtswaltz.normal_dmg`<br>极夜二重奏·普通攻击增伤 | on_hit / collect | 装备者在前台以元素战技命中敌人（含点按与长按；装备者任意命中都占用限频：同帧及下一帧只处理第一次命中，同 gcsim） | 5 秒内普通攻击造成的伤害提升 20%/25%/30%/35%/40%，再次触发刷新持续时间（命中时实时读取） | [on_weapon_hit](../../src/gi_simulator/equipment/weapons/mitternachtswaltz/mechanics.py) |
| `weapon:mitternachtswaltz.expiry`<br>效果结束 | expiry | 5 秒持续时间结束，或 2 帧命中限频结束 | 移除对应增伤或恢复命中判定 | [expire_in_place](../../src/gi_simulator/equipment/weapons/mitternachtswaltz/mechanics.py) |

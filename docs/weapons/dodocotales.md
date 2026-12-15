# weapon:dodocotales 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:dodocotales.charged_dmg`<br>嘟嘟！大冒险·重击增伤 | on_hit / collect | 装备者在前台以普通攻击命中敌人（不含反应伤害） | 6 秒内重击造成的伤害提升 16%/20%/24%/28%/32%，再次触发刷新持续时间（命中时实时读取） | [on_weapon_hit](../../src/gi_simulator/equipment/weapons/dodoco_tales/mechanics.py) |
| `weapon:dodocotales.attack`<br>嘟嘟！大冒险·攻击力提升 | on_hit / collect | 装备者在前台以重击命中敌人（不含反应伤害） | 6 秒内攻击力提升 8%/10%/12%/14%/16%，再次触发刷新持续时间 | [on_weapon_hit](../../src/gi_simulator/equipment/weapons/dodoco_tales/mechanics.py) |
| `weapon:dodocotales.expiry`<br>增益到期 | expiry | 6 秒（360 帧）持续时间结束（到期帧仍生效，下一帧失效） | 清除对应的重击增伤或攻击力加成 | [expire_in_place](../../src/gi_simulator/equipment/weapons/dodoco_tales/mechanics.py) |

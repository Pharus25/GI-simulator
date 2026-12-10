# weapon:angelosheptades 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:angelosheptades.atk`<br>末临者的华冠·攻击力 | collect | 装备即生效 | 按精炼提升装备者攻击力百分比 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/angelos_heptades/mechanics.py) |
| `weapon:angelosheptades.light`<br>先导之光 | collect | 先导之光持续期间，作用于当前场上角色；魔导·秘仪下后台魔导角色获得 50%（命中时实时读取） | 按装备者攻击力每 1000 点提供全伤害加成（有精炼上限，战斗中每 0.5 秒刷新） | [party_light_buffs](../../src/gi_simulator/equipment/weapons/angelos_heptades/mechanics.py) |
| `weapon:angelosheptades.shield`<br>先导之光 / 指引者的餍足 | event | 装备者创造护盾（护盾事件，后台亦可）；回能每 14 秒至多一次 | 开启或刷新 20 秒先导之光；冷却就绪时为装备者恢复元素能量 | [on_shield_created](../../src/gi_simulator/equipment/weapons/angelos_heptades/mechanics.py) |
| `weapon:angelosheptades.expiry`<br>末临者的华冠·到期与冷却 | expiry | 20 秒先导之光结束或 14 秒回能冷却结束 | 移除先导之光或恢复回能触发资格 | [expire_angelos_heptades](../../src/gi_simulator/equipment/weapons/angelos_heptades/mechanics.py) |

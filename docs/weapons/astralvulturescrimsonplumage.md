# weapon:astralvulturescrimsonplumage 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:astralvulturescrimsonplumage.attack`<br>扩散后攻击力提高 | event | 装备者在场触发扩散或星扩散（gcsim：只计装备者自己在场时的反应） | 十二秒内攻击力按精炼提高 | [activate_attack](../../src/gi_simulator/equipment/weapons/astral_vultures_crimson_plumage/mechanics.py) |
| `weapon:astralvulturescrimsonplumage.damage`<br>重击与元素爆发增伤 | hit | 队伍中存在至少 1 / 2 名与装备者元素类型不同的角色 | 装备者的重击与元素爆发伤害按精炼与人数提高 | [damage_buffs](../../src/gi_simulator/equipment/weapons/astral_vultures_crimson_plumage/mechanics.py) |
| `weapon:astralvulturescrimsonplumage.expiry`<br>效果结束 | expiry | 攻击力提高的十二秒结束 | 清除攻击力提高 | [expire_astral_vulture](../../src/gi_simulator/equipment/weapons/astral_vultures_crimson_plumage/mechanics.py) |

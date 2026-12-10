# weapon:beaconofthereedsea 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:beaconofthereedsea.skill_attack`<br>沙海守望·元素战技攻击力 | hit | 装备者的元素战技命中敌人（前后台均可） | 攻击力按精炼提升，持续 8 秒（刷新） | [on_skill_hit](../../src/gi_simulator/equipment/weapons/beacon_of_the_reed_sea/mechanics.py) |
| `weapon:beaconofthereedsea.damaged_attack`<br>沙海守望·受伤攻击力 | event | 装备者受到伤害导致生命值降低（前后台均可） | 攻击力按精炼提升，持续 8 秒（刷新） | [observe_damage_taken](../../src/gi_simulator/equipment/weapons/beacon_of_the_reed_sea/mechanics.py) |
| `weapon:beaconofthereedsea.unshielded_hp`<br>沙海守望·生命值上限 | party_buffs | 装备者不处于护盾庇护下（处于后台或 ActionRequest.shielded 为 False；按帧战斗由护盾系统判定） | 生命值上限按精炼提升 | [unshielded_hp_buffs](../../src/gi_simulator/equipment/weapons/beacon_of_the_reed_sea/mechanics.py) |
| `weapon:beaconofthereedsea.expiry`<br>攻击力增益结束 | expiry | 8 秒持续时间结束 | 结束对应攻击力提升 | [expire_beacon](../../src/gi_simulator/equipment/weapons/beacon_of_the_reed_sea/mechanics.py) |

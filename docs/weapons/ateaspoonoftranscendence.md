# weapon:ateaspoonoftranscendence 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:ateaspoonoftranscendence.attack`<br>攻击力提升 | collect | 装备即生效 | 攻击力按精炼提升 | [collect_passive_buffs](../../src/gi_simulator/equipment/weapons/teaspoon_of_transcendence/mechanics.py) |
| `weapon:ateaspoonoftranscendence.stack`<br>超越 | hit | 装备者的重击命中敌人，每 0.2 秒至多一次 | 获得一层超越，持续五秒（刷新），至多三层 | [gain_stack](../../src/gi_simulator/equipment/weapons/teaspoon_of_transcendence/mechanics.py) |
| `weapon:ateaspoonoftranscendence.stellar`<br>超越·星反应增伤 | prepare_reaction_damage | 拥有超越 | 装备者造成的星超导与星扩散反应伤害每层按精炼提升 | [stellar_modifiers](../../src/gi_simulator/equipment/weapons/teaspoon_of_transcendence/mechanics.py) |
| `weapon:ateaspoonoftranscendence.expiry`<br>效果结束 | expiry | 超越五秒或叠层间隔结束 | 清除层数或恢复可叠层 | [expire_teaspoon](../../src/gi_simulator/equipment/weapons/teaspoon_of_transcendence/mechanics.py) |
